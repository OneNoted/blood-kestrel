import tempfile
from pathlib import Path
from link_lines import rows
from objects import FLAGS, link
from oracle import kestrel, run


def check(root, arch):
    src, obj = root/"align.s", root/"align.o"
    pad = "c.nop" if arch.endswith("c") else "nop"
    code = [".option relax", ".globl _start", ".type _start,@function", "_start:", "call finish"]
    for i, size in enumerate([8, 16, 8, 32, 4, 64, 16, 32, 8, 64]):
        code.extend([pad]*(i%5))
        code.extend([f".balign {size}", f"p{i}:", "addi a0,a0,1"])
    code.extend(["ebreak", ".size _start,.-_start", "finish:", "li a0,32", "ret",
                 ".data", ".word p0,p2,p4,p6,p8,finish"])
    src.write_text("\n".join(code)+"\n")
    run("clang", *FLAGS, "-mrelax", "-g", f"-march={arch}", "-c", src, "-o", obj)
    relocs = run("llvm-readelf", "-r", obj).count(b"R_RISCV_ALIGN")
    assert relocs >= 8
    reference = link(root, "ref", [obj])
    image = root/"own.elf"
    kestrel("link", "0x80000000", "_start", image, "--debug-lines", obj)
    run("llvm-objcopy", "-O", "binary", image, root/"own.bin")
    assert (root/"own.bin").read_bytes() == reference
    assert rows(image) == rows(root/"ref.elf")
    commands = root/"check.dbg"
    commands.write_text("continue\nexpect stop,ebreak\nexpect a0,42\n")
    kestrel("debug", image, commands)
    print(arch, relocs, "alignment sites, source ranges and patched pointers matched LLD")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        for arch in ("rv32im", "rv32imc"):
            check(Path(d), arch)
