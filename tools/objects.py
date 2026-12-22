import tempfile
from pathlib import Path
from oracle import kestrel, run


HELLO = Path("examples/hello")
FLAGS = ("--target=riscv32", "-march=rv32im", "-mabi=ilp32", "-mno-relax", "-ffreestanding", "-Os")


def compile_c(source, out):
    run("clang",*FLAGS,"-c",source,"-o",out)


def link(root, prefix, objects):
    out = root/f"{prefix}.elf"
    binary = out.with_suffix(".bin")
    run("ld.lld","--no-relax","-T",HELLO/"memory.ld",*objects,"-o",out)
    run("llvm-objcopy","-O","binary",out,binary)
    return binary.read_bytes()


def compare(root, source, extras):
    ours, ref = root/"kestrel.o", root/"clang.o"
    kestrel("obj",source,ours)
    compile_c(source,ref)
    actual = link(root,"kestrel",[ours,*extras])
    expected = link(root,"clang",[ref,*extras])
    assert actual == expected, (source,actual.hex(),expected.hex())
    print(source.name, len(actual), "load bytes identical after LLD")
    return run("llvm-readelf","-r","-s","-A",ours).decode()


def main():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        c_obj = root/"main.o"
        compile_c(HELLO/"main.c",c_obj)
        info = compare(root,HELLO/"start.s",[c_obj])
        for token in ("FUNC", "GLOBAL", "UND main", "R_RISCV_CALL_PLT", "R_RISCV_PCREL_LO12_I", "rv32i2p1_m2p0"):
            assert token in info, token
        dis = run("llvm-objdump","-d",root/"kestrel.o")
        assert b"<unknown>" not in dis and b"mul" in dis
        info = compare(root,Path("examples/checksum.s"),[])
        assert "R_RISCV_32" in info and "R_RISCV_JAL" in info
        modifiers = root/"patch.s"
        modifiers.write_text(""".globl _start
_start:
    lui t0,%hi(dest)
    lw a0,%lo(dest)(t0)
    sw a1,%lo(dest+4)(t0)
here:
    auipc t1,%pcrel_hi(dest)
    sw a0,%pcrel_lo(here)(t1)
    ret
.data
    .space 2032
dest:
    .word 123, 456
""")
        info = compare(root,modifiers,[])
        for name in ("HI20","LO12_I","LO12_S","PCREL_LO12_S"):
            assert f"R_RISCV_{name}" in info


if __name__ == "__main__":
    main()
