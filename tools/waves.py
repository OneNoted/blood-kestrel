import tempfile
from pathlib import Path
from oracle import kestrel, run


DEMO = Path("examples/beacon")
SOURCE = DEMO/"beacon.s"
BENCH = DEMO/"button.bench"


def read_wave(path):
    names, widths, edges, current = {}, {}, {}, {}
    stamp = -1
    for line in path.read_text().splitlines():
        if line.startswith("$var"):
            _, _, width, key, name, end = line.split()
            assert key not in names and end == "$end"
            names[key], widths[key] = name, int(width)
        elif line.startswith("#"):
            time = int(line[1:])
            assert time > stamp and time % 10 == 0
            stamp = time
            edges[stamp//10] = {}
        elif line.startswith(("0", "1", "b")):
            value, key = line[1:].split() if line.startswith("b") else (line[0], line[1:])
            assert len(value) == widths[key] and current.get(key) != value
            current[key] = value
            edges[stamp//10][names[key]] = int(value, 2)
    assert len(edges[0]) == len(names) == 10
    return edges


def verify(wave):
    assert max(wave) == 280
    state, serial = {}, bytearray()
    for tick in range(281):
        state.update(wave.get(tick, {}))
        duty = 15 if 117 <= tick < 197 else 5
        level = tick >= 17 and (tick-17) % 20 < duty
        button = int(100 <= tick < 180)
        assert state["external"] == button
        assert state["pins"] == button | (level << 8), (tick, state)
        assert state["pwm"] == level
        if state["uart_count"] != len(serial):
            assert state["uart_count"] == len(serial)+1
            serial.append(state["uart_tx"])
    assert serial == b"?+!-.\n" and state["waiting"]


def check(root):
    ours, ref = root/"beacon.elf", root/"clang.elf"
    obj, wave = root/"beacon.o", root/"bench.vcd"
    kestrel("obj", SOURCE, obj)
    kestrel("link", "0x80000000", "_start", ours, obj)
    run("clang", "--target=riscv32", "-march=rv32im_zicsr", "-mno-relax", "-c", SOURCE, "-o", obj)
    run("ld.lld", "--no-relax", "-Ttext=0x80000000", obj, "-o", ref)
    for elf in [ours, ref]:
        assert kestrel("bench", elf, BENCH, wave) == b"?+!-.\n"
        verify(read_wave(wave))
        print(elf.name, "GPIO, duty cycle and UART matched the waveform model")
    bad = root/"bad.bench"
    bad.write_text("limit 5\nstop limit\ncheck 0,1,1\n")
    before = wave.read_bytes()
    kestrel("bench", ours, bad, wave, expected=2)
    assert wave.read_bytes() == before


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        check(Path(d))
