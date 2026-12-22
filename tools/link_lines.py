import tempfile
from pathlib import Path
from objects import FLAGS, HELLO, link
from oracle import kestrel, run


def rows(image):
    previous = None
    output = []
    for line in run("llvm-dwarfdump", "--debug-line", image).decode().splitlines():
        if not line.startswith("0x"):
            continue
        address, n, col, *_ = line.split()
        pc = int(address, 16)
        if previous and pc > previous[0]:
            output.append((*previous, pc))
        previous = None if "end_sequence" in line else (pc, int(n), int(col), "is_stmt" in line)
    return output


def compare(root, version, relaxed):
    startup, main, lib = root/"boot.o", root/"main.o", root/"main.a"
    kestrel("obj", HELLO/"start.s", startup, "--debug-lines")
    flags = ["-mrelax" if relaxed else "-mno-relax", f"-gdwarf-{version}"]
    run("clang", *FLAGS, "-march=rv32imc", *flags, "-ffunction-sections",
        "-fdebug-compilation-dir=.", "-c", HELLO/"main.c", "-o", main)
    run("llvm-ar", "rcs", lib, main)
    reference = link(root, "ref", [startup, lib])
    expected = rows(root/"ref.elf")
    image, raw = root/"debug.elf", root/"debug.bin"
    kestrel("link", "0x80000000", "_start", image, "--gc-sections", "--debug-lines", startup, lib)
    run("llvm-dwarfdump", "--verify", image)
    run("llvm-objcopy", "-O", "binary", image, raw)
    assert raw.read_bytes() == reference
    actual = rows(image)
    assert actual and actual == expected, (actual, expected)
    session = kestrel("debug", image, HELLO/"mixed.dbg").decode()
    for location in ("start.s:5:", "main.c:15:", "start.s:21:", "main.c:16:"):
        assert location in session, session
    print(f"DWARF {version} relax={relaxed}: {len(actual)} records and {len(reference)} load bytes matched LLD")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        for version in (4, 5):
            for relaxed in (False, True):
                compare(Path(d), version, relaxed)
