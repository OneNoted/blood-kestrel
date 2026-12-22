import re
import tempfile
from collections import Counter
from pathlib import Path
from gallery import BOARD, CONFIG, DEMO, PLANS, build
from oracle import kestrel, run
from waves import read_wave


def check_trace(path, glyphs):
    wave = read_wave(path)
    state, pairs = {}, Counter()
    previous = None
    uart = bytearray()
    lamps = []
    for tick in range(1601):
        state.update(wave.get(tick, {}))
        if previous is not None:
            pairs[previous, state["pc"]] += 1
        previous = None if state["waiting"] else state["pc"]
        if state["uart_count"] > len(uart):
            uart.append(state["uart_tx"])
        if tick in (300, 600, 900, 1200):
            assert state["waiting"] and state["pending"] and state["mip"] & 2048
        lamps.append(bool(state["pins"] & 512))
    assert state["waiting"] and uart == glyphs
    duty = {ord(">"): 24, ord("<"): 24, ord("L"): 64, ord("!"): 64, ord("?"): 0, ord("."): 0}
    for i, glyph in enumerate(glyphs):
        start = i*300+218
        assert sum(lamps[start:start+64]) == duty[glyph]
    return pairs


def check_counts(path, pairs, firmware):
    listing = run("llvm-objdump", "-d", "-M", "no-aliases", firmware).decode()
    sizes = {int(pc, 16): len(word)//2 for pc, word in re.findall(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s", listing, re.M)}
    ranges = run("llvm-dwarfdump", "--debug-line", firmware).decode()
    rows, previous = {}, None
    for line in ranges.splitlines():
        if line.strip().startswith("name:"):
            filename = line.split('"')[1]
        if not line.startswith("0x"):
            continue
        address, n, *_ = line.split()
        pc = int(address, 16)
        if previous:
            start, number = previous
            if number:
                for pos in range(start, pc, 2):
                    if pos in sizes:
                        rows[pos] = filename, number
        previous = None if "end_sequence" in line else (pc, int(n))
    counts, peak = Counter(), Counter()
    for (pc, dest), count in pairs.items():
        counts[pc] += count
    for pc, count in counts.items():
        if pc in rows:
            peak[rows[pc]] = max(peak[rows[pc]], count)
    measured = {}
    seen = set()
    for row in path.read_text().splitlines():
        name, _, data = row.partition(":")
        if name == "SF":
            filename = data
        elif name == "DA":
            n, count = map(int, data.split(","))
            measured[filename, n] = count
        elif name == "BRDA":
            n, pc, edge, count = map(int, data.split(","))
            assert rows[pc] == (filename, n)
            fallthrough = pairs[pc, pc+sizes[pc]]
            assert count == (counts[pc]-fallthrough if edge else fallthrough)
            assert count > 0
            seen.add((pc, edge))
    assert measured == peak and len(seen) >= 12
    print(len(measured), "source counts and", len(seen), "edge counts match PC traces and LLVM")


def verify(root):
    firmware = build(root)
    other = root/"lld.elf"
    run("ld.lld", "--gc-sections", "--no-relax", "-T", BOARD/"memory.ld",
        root/"boot.o", root/"listen.o", root/"panel.o", "-o", other)
    kestrel("compare", firmware, other)
    session = kestrel("debug-reset", CONFIG, firmware, DEMO/"demo.dbg")
    assert b"panel.c:42:" in session and b"trap " in session and b"ok pwm.live_duty" in session
    pairs = Counter()
    for plan, expected in zip(PLANS, (b".><>.", b".?L!.")):
        trace = root/"plan.vcd"
        assert kestrel("bench-reset", CONFIG, firmware, plan, trace) == expected
        pairs.update(check_trace(trace, expected))
        assert kestrel("bench-reset", CONFIG, other, plan) == expected
    info = root/"gallery.info"
    kestrel("cover-reset", CONFIG, firmware, info, *PLANS)
    check_counts(info, pairs, firmware)
    previous = info.read_bytes()
    bad = root/"fail.bench"
    bad.write_text('limit 20\nstop limit\nuart "impossible"\n')
    kestrel("cover-reset", CONFIG, firmware, info, *PLANS, bad, expected=2)
    assert info.read_bytes() == previous


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        verify(Path(d))
