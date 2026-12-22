import tempfile
from pathlib import Path
from objects import compile_c, link, HELLO
from oracle import kestrel, run


def check(root):
    main, start, dead = root/"main.o", root/"platform_startup_and_math.o", root/"dead.o"
    compile_c(HELLO/"main.c", main)
    kestrel("obj", HELLO/"start.s", start)
    unused = root/"dead.s"
    unused.write_text(".global unused\nunused: call missing_symbol\n")
    kestrel("obj", unused, dead)
    members = [dead, main, start]
    own = root/"libkestrel.a"
    kestrel("ar", own, *members)
    first = own.read_bytes()
    kestrel("ar", own, *members)
    assert own.read_bytes() == first
    table = run("llvm-nm", "--print-armap", own)
    for symbol in ["_start", "sum_squares", "putc"]:
        assert f"{symbol} in {start.name}".encode() in table
    assert b"missing_symbol in" not in table
    assert run("llvm-ar", "p", own, main.name) == main.read_bytes()
    expected = link(root, "reference", [start, main])
    variants = [own]
    for name in ["gnu", "bsd"]:
        lib = root/f"lib{name}.a"
        run("llvm-ar", f"--format={name}", "rcs", lib, *members)
        variants.append(lib)
    for library in variants:
        listing = kestrel("ar-list", library).decode().splitlines()
        assert listing == [f"{item.stat().st_size} {item.name}" for item in members]
        for item in members:
            copy = root/"copy.o"
            kestrel("ar-get", library, item.name, copy)
            assert copy.read_bytes() == item.read_bytes()
        elf = root/"own.elf"
        kestrel("link", "0x80000000", "_start", elf, library)
        trace = kestrel("link-trace", "0x80000000", "_start", library)
        assert b"entry needs _start" in trace and b"needs main" in trace and b"dead.o" not in trace
        run("llvm-objcopy", "-O", "binary", elf, root/"own.bin")
        assert (root/"own.bin").read_bytes() == expected
        assert link(root, "lld", [library]) == expected
        for program in [elf, root/"lld.elf"]:
            assert kestrel("run", program) == b"Sum of squares = 204\n"
        print(library.name, "member recovery, lazy selection and linked program matched LLVM")
    broken = root/"truncated.a"
    broken.write_bytes(own.read_bytes()[:-1])
    kestrel("ar-list", broken, expected=2)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        check(Path(d))
