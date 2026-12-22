import random
import tempfile
from pathlib import Path
from oracle import kestrel, run
from objects import FLAGS, HELLO, link


def compile_compact(source, out):
    run("clang", *FLAGS, "-march=rv32imc", "-c", source, "-o", out)


def corpus():
    rng = random.Random(20495)
    yield from ("c.nop", "c.ebreak")
    for _ in range(20):
        rd, rs = (f"x{rng.randrange(1,32)}" for _ in range(2))
        a, b = (f"x{rng.randrange(8,16)}" for _ in range(2))
        for op in ("jr", "jalr"):
            yield f"c.{op} {rd}"
        for op in ("add", "mv"):
            yield f"c.{op} {rd},{rs}"
        for op in ("sub", "xor", "or", "and"):
            yield f"c.{op} {a},{b}"
        for op in ("lw", "sw"):
            yield f"c.{op} {a},{4*rng.randrange(32)}({b})"
            yield f"c.{op}sp {rd},{4*rng.randrange(64)}(sp)"
        for op in ("srli", "srai"):
            yield f"c.{op} {a},{rng.randrange(1,32)}"
        yield f"c.slli {rd},{rng.randrange(1,32)}"
        yield f"c.addi4spn {a},sp,{4*rng.randrange(1,256)}"
        yield f"c.addi16sp sp,{16*(rng.randrange(-32,32) or 1)}"
        yield f"c.addi {rd},{rng.randrange(-32,32) or 1}"
        yield f"c.andi {a},{rng.randrange(-32,32)}"
        yield f"c.li {rd},{rng.randrange(-32,32)}"
        yield f"c.lui {a},{(rng.randrange(-32,32) or 1) & 0xfffff}"
        for op in ("beqz", "bnez"):
            yield f"c.{op} {a},{2*rng.randrange(-128,128)}"
        for op in ("j", "jal"):
            yield f"c.{op} {2*rng.randrange(-1024,1024)}"


def check_words(root):
    source, obj, raw = root/"words.s", root/"words.o", root/"words.bin"
    lines = list(corpus())
    source.write_text("\n".join(lines)+"\n")
    kestrel("asm", source, raw)
    actual = raw.read_bytes()
    assert len(actual) == 2*len(lines)
    for step in range(2):
        compile_compact(source, obj)
        run("llvm-objcopy", "--only-section=.text", "-O", "binary", obj, raw)
        assert raw.read_bytes() == actual, step
        source.write_bytes(kestrel("dis", raw))
    print("Both directions agree on", len(lines), "compact instructions")


def check_link(root):
    main, start, ref = root/"main.o", root/"start.o", root/"ref.o"
    compile_compact(HELLO/"main.c", main)
    compile_compact(HELLO/"tiny.s", ref)
    kestrel("obj", HELLO/"tiny.s", start)
    info = run("llvm-readelf", "-r", "-h", "-A", start)
    for token in [b"R_RISCV_RVC_BRANCH", b"R_RISCV_RVC_JUMP", b"_c2p0", b"RVC"]:
        assert token in info, token
    assert link(root, "reference", [ref, main]) == link(root, "tiny", [start, main])
    for name in ("tiny.s", "start.s"):
        kestrel("obj", HELLO/name, start)
        expected = link(root, "lld", [start, main])
        linked = root/"linked.elf"
        kestrel("link", "0x80000000", "_start", linked, start, main)
        run("llvm-objcopy", "-O", "binary", linked, root/"linked.bin")
        assert expected == (root/"linked.bin").read_bytes()
        for elf in [linked, root/"lld.elf"]:
            assert kestrel("run", elf) == b"Sum of squares = 204\n"
        print(name, len(expected), "load bytes, LLD and Kestrel executables agree")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        check_words(Path(d))
        check_link(Path(d))
