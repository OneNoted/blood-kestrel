import struct
import tempfile
from pathlib import Path
from compressed import compile_compact
from objects import compile_c
from oracle import kestrel, run


DEMO = Path("examples/board")
CONFIG = DEMO/"sparrow.board"


def boundaries(image):
    lines = run("llvm-nm", image).decode().splitlines()
    return {name: int(addr, 16) for addr, _, name in map(str.split, lines) if name.startswith("__")}


def compare(root, objects, name):
    own, lld = root/f"{name}.elf", root/"lld.elf"
    binary = root/f"{name}.bin"
    kestrel("flash", CONFIG, own, *objects)
    kestrel("flash-bin", CONFIG, binary, *objects)
    run("ld.lld", "--no-relax", "-O0", "-T", DEMO/"memory.ld", *objects, "-o", lld)
    assert boundaries(own) == boundaries(lld)
    assert len(boundaries(own)) == 10
    for image in (own, lld):
        run("llvm-objcopy", "-O", "binary", image, root/"physical.bin")
        assert binary.read_bytes() == (root/"physical.bin").read_bytes()
        elf = image.read_bytes()
        table, = struct.unpack_from("<I", elf, 28)
        count, = struct.unpack_from("<H", elf, 44)
        for i in range(count):
            kind, offset, vaddr, paddr, size, mem, flags, _ = struct.unpack_from("<8I", elf, table+32*i)
            if kind != 1 or not size:
                continue
            assert 0x08000000 <= paddr < 0x08040000
            if flags & 2:
                assert vaddr == 0x20000000 and paddr == boundaries(image)["__data_load"]
            else:
                assert paddr == vaddr
            start = paddr-0x08000000
            assert elf[offset:offset+size] == binary.read_bytes()[start:start+size]
        if name == "tail":
            assert kestrel("reset", CONFIG, image, "500") == b"!"
        else:
            assert kestrel("reset", CONFIG, image, "2000") == b"alerts=4 total=449\n"
            result = kestrel("debug-reset", CONFIG, image, DEMO/"check.dbg")
            assert b"ok uart" in result
    print(name, binary.stat().st_size, "flash bytes, boundaries and cold start agree")


def verify(root):
    boot, main = root/"boot.o", root/"main.o"
    kestrel("obj", DEMO/"boot.s", boot)
    for compiler, name in [(compile_c, "alerts"), (compile_compact, "tiny")]:
        compiler(DEMO/"main.c", main)
        compare(root, [boot, main], name)
    odd = root/"tail.s"
    odd.write_text(""".globl main
main:
    la a0,src
    lbu a1,2(a0)
    la a0,dest
    lbu a2,4(a0)
    add a1,a1,a2
    li t0,0x10000000
    sb a1,0(t0)
    ret
.rodata
    .byte 9
.data
    .balign 16
src:
    .byte 1,2,33
.bss
dest:
    .zero 5
""")
    kestrel("obj", odd, main)
    compare(root, [boot, main], "tail")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        verify(Path(d))
