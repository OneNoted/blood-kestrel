import random
import tempfile
from pathlib import Path
from board import CONFIG, DEMO
from compressed import compile_compact
from objects import compile_c
from oracle import kestrel, run


def check_board(root, compact):
    boot, main = root/"boot.o", root/"main.o"
    elf, raw = root/"alerts.elf", root/"alerts.bin"
    ihex, srec = root/"llvm.hex", root/"gnu.srec"
    isa = "rv32imc" if compact else "rv32im"
    compiler = compile_compact if compact else compile_c
    compiler(DEMO/"main.c", main)
    kestrel("obj", DEMO/"boot.s", boot)
    kestrel("flash", CONFIG, elf, boot, main)
    run("llvm-objcopy", "-O", "binary", elf, raw)
    run("llvm-objcopy", "-O", "ihex", elf, ihex)
    run("objcopy", "-I", "elf32-little", "-O", "srec", elf, srec)
    for source in [ihex, srec]:
        kestrel("compare", elf, source)
        assert kestrel("run-image", CONFIG, isa, source, "2000") == b"alerts=4 total=449\n"
    for tool, fmt, source in [("llvm-objcopy", "ihex", srec), ("objcopy", "srec", ihex)]:
        converted = root/"converted"
        result = root/"result"
        kestrel("convert", fmt, source, converted)
        run(tool, "-I", fmt, "-O", "binary", converted, result)
        assert result.read_bytes() == raw.read_bytes()
        kestrel("compare", source, converted)
        damaged = bytearray(converted.read_bytes())
        damaged[6] = 48 if damaged[6] != 48 else 49
        converted.write_bytes(damaged)
        kestrel("convert", "bin", converted, result, expected=2)
        assert result.read_bytes() == raw.read_bytes()
    print(isa, "LLVM and GNU images start successfully and round-trip both ways")


def ihex_line(kind, offset, data):
    raw = bytes([len(data)]) + offset.to_bytes(2, "big") + bytes([kind]) + data
    return ":" + (raw + bytes([-sum(raw) % 256])).hex()


def check_sparse(root):
    rng = random.Random(6318)
    lines = []
    expected = bytearray([255] * 8192)
    for start in range(0, len(expected), 128):
        payload = rng.randbytes(rng.randrange(1, 120))
        expected[start:start+len(payload)] = payload
        addr = 0xff00+start
        lines.append([ihex_line(4, 0, (addr >> 16).to_bytes(2, "big")), ihex_line(0, addr & 65535, payload)])
    expected = expected[:start+len(payload)]
    rng.shuffle(lines)
    text = [line for pair in lines for line in pair]
    text.extend([ihex_line(5, 0, (0xff00).to_bytes(4, "big")), ihex_line(1, 0, b"")])
    source, binary = root/"scattered.hex", root/"flat.bin"
    source.write_text("\n".join(text))
    for fmt in ("ihex", "srec"):
        out = root/f"ordered.{fmt}"
        kestrel("convert", fmt, source, out)
        kestrel("compare", source, out)
        kestrel("convert", "bin", out, binary)
        assert binary.read_bytes() == expected
        run("objcopy", "-I", fmt, "-O", "binary", "--gap-fill=0xff", out, binary)
        assert binary.read_bytes() == expected
    print("64 shuffled ranges crossing the 64 KiB boundary matched the sparse reference")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        for compact in [False, True]:
            check_board(Path(d), compact)
        check_sparse(Path(d))
