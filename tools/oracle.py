import random
import subprocess
import tempfile
from pathlib import Path


def run(*args, expected=0):
    p = subprocess.run(args,capture_output=True,timeout=30)
    if p.returncode != expected:
        raise AssertionError((args,p.stderr.decode()))
    return p.stdout


def kestrel(*args, expected=0):
    return run("transfusion","run","--",*args,expected=expected)


def reference(source, root):
    obj = root/"reference.o"
    raw = root/"reference.bin"
    run("clang","--target=riscv32","-march=rv32im_zifencei","-mno-relax","-c",source,"-o",obj)
    run("llvm-objcopy","--only-section=.text","-O","binary",obj,raw)
    return raw.read_bytes()


def corpus():
    rng = random.Random(49012)
    def reg():
        return f"x{rng.randrange(32)}"
    for _ in range(10):
        for op in "add sub sll slt sltu xor srl sra or and mul mulh mulhsu mulhu div divu rem remu".split():
            yield f"{op} {reg()}, {reg()}, {reg()}"
        for op in "addi slti sltiu xori ori andi".split():
            yield f"{op} {reg()}, {reg()}, {rng.randrange(-2048,2048)}"
        for op in "slli srli srai".split():
            yield f"{op} {reg()}, {reg()}, {rng.randrange(32)}"
        for op in "lui auipc".split():
            yield f"{op} {reg()}, {rng.randrange(1<<20)}"
        for op in "lb lh lw lbu lhu sb sh sw jalr".split():
            yield f"{op} {reg()}, {rng.randrange(-2048,2048)}({reg()})"
        for op in "beq bne blt bge bltu bgeu".split():
            yield f"{op} {reg()}, {reg()}, {2*rng.randrange(-2048,2048)}"
        yield f"jal {reg()}, {2*rng.randrange(-524288,524288)}"
    yield from ("fence", "fence rw, w","ecall","ebreak","fence.i")


def main():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        source, raw, canonical = root/"corpus.s",root/"code.bin",root/"decoded.s"
        lines = list(corpus())
        source.write_text("\n".join(lines)+"\n")
        for path in [source,Path("examples/dot.s")]:
            expected = reference(path,root)
            kestrel("asm",path,raw)
            assert raw.read_bytes() == expected
            canonical.write_bytes(kestrel("dis",raw))
            assert reference(canonical,root) == expected
        print(f"Matched {len(lines)} RV32IM and fence words and dot.s against Clang in both directions")


if __name__ == "__main__":
    main()
