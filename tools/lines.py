import tempfile
from pathlib import Path
from objects import FLAGS, HELLO, link
from oracle import kestrel, run


def expected_rows(image):
    previous = None
    result = []
    for row in run("llvm-dwarfdump", "--debug-line", image).decode().splitlines():
        if not row.startswith("0x"):
            continue
        address, line, column, *_ = row.split()
        pc = int(address, 16)
        if previous and pc > previous[0]:
            start, flag, location = previous
            result.append(f"0x{start:08x} 0x{pc:08x} {flag} {location}")
        if "end_sequence" in row:
            previous = None
        else:
            previous = pc, "S" if "is_stmt" in row else "-", f"{HELLO}/main.c:{line}:{column}"
    assert result and previous is None
    return result


def compare(image):
    expected = expected_rows(image)
    actual = kestrel("lines", image).decode().splitlines()
    assert actual == expected, (actual, expected)
    session = kestrel("debug", image, HELLO/"source.dbg").decode()
    for line in (15, 16):
        assert f"{HELLO}/main.c:{line}:" in session, session
    print(image.name, len(actual), "DWARF ranges matched, verified frame entry, source step and UART")


def check(root, version, arch):
    startup, main = root/"start.o", root/"main.o"
    kestrel("obj", HELLO/"start.s", startup)
    run("clang", *FLAGS, f"-march={arch}", f"-gdwarf-{version}", "-ffunction-sections",
        "-fdebug-compilation-dir=.", "-c", HELLO/"main.c", "-o", main)
    prefix = f"{arch}-dwarf{version}"
    link(root, prefix, [startup, main])
    compare(root/f"{prefix}.elf")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        for version in (2, 3, 4, 5):
            for arch in ("rv32im", "rv32imc"):
                check(Path(d), version, arch)
