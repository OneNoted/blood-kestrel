import random
import tempfile
from pathlib import Path
from objects import FLAGS, link
from oracle import kestrel, run


ARCH = "rv32imac_zabha_zacas"
DEMO = Path("examples/tickets")
OPS = "amoadd amoswap amoxor amoor amoand amomin amomax amominu amomaxu amocas".split()


def words(root):
    rng = random.Random(912)
    src, obj, raw = root/"words.s", root/"words.o", root/"words.bin"
    lines = []
    for op in [*OPS, "lr", "sc"]:
        sizes = "bhwd" if op == "amocas" else "w" if op in ("lr", "sc") else "bhw"
        for size in sizes:
            for suffix in ("", ".aq", ".rl", ".aqrl"):
                stride = 2 if size == "d" else 1
                rd, src2 = [rng.randrange(0, 32, stride) for _ in range(2)]
                base = rng.randrange(32)
                arg = "" if op == "lr" else f"x{src2}, "
                lines.append(f"{op}.{size}{suffix} x{rd}, {arg}(x{base})")
    src.write_text("\n".join(lines)+"\n")
    kestrel("asm", src, raw)
    actual = raw.read_bytes()
    assert len(actual) == 4*len(lines)
    for _ in range(2):
        run("clang", *FLAGS, f"-march={ARCH}", "-c", src, "-o", obj)
        run("llvm-objcopy", "--only-section=.text", "-O", "binary", obj, raw)
        assert raw.read_bytes() == actual
        src.write_bytes(kestrel("dis", raw))
    assert src.read_text().splitlines() == lines
    print(len(lines), "LLVM atomic encodings matched in both directions")


def signed(value, width):
    top = 1 << (width-1)
    return (value ^ top)-top


def result(name, a, b, expected, width):
    signed_order = lambda n: signed(n, width)
    return {
        "amoadd": a+b,
        "amoswap": b,
        "amoxor": a^b,
        "amoor": a|b,
        "amoand": a&b,
        "amomin": min(a,b,key=signed_order),
        "amomax": max(a,b,key=signed_order),
        "amominu": min(a,b),
        "amomaxu": max(a,b),
        "amocas": b if a == expected else a,
    }[name]


def cases(root):
    rng = random.Random(1149)
    code = [".globl _start", "_start: la t0,items"]
    data = [".data", ".balign 8", "items:"]
    script = ["step 2"]
    n = 0
    for name in OPS:
        for size in ("bhwd" if name == "amocas" else "bhw"):
            width = 8 << "bhwd".index(size)
            mask = (1 << width)-1
            for i in range(6):
                a, b, expected = [rng.getrandbits(64) for _ in range(3)]
                if i%2 == 0:
                    expected = a & mask
                value = result(name, a&mask, b&mask, expected&mask, width)
                updated = (a & ~mask) | (value & mask)
                old = signed(a & mask,width)
                words = [hex(v >> shift & 0xffffffff) for v in (a,b,expected) for shift in (0,32)]
                data.append(".word "+",".join(words))
                code.extend(("lw a0,16(t0)", "lw a1,20(t0)", "lw a2,8(t0)", "lw a3,12(t0)",
                             f"{name}.{size} a0,a2,(t0)", "addi t0,t0,24"))
                script.extend(("step 5", f"expect a0,{old & 0xffffffff}", f"expect word,%t0,{updated & 0xffffffff}",
                               f"expect word,%t0+4,{updated >> 32}", "step"))
                if width == 64:
                    script.append(f"expect a1,{old >> 32 & 0xffffffff}")
                n += 1
    src, obj, image = root/"cases.s", root/"cases.o", root/"cases.elf"
    src.write_text("\n".join([*code, "ebreak", *data])+"\n")
    run("clang", *FLAGS, "-march=rv32ima_zabha_zacas", "-c", src, "-o", obj)
    kestrel("link", "0x80000000", "_start", image, obj)
    commands = root/"cases.dbg"
    commands.write_text("\n".join([*script,"continue","expect stop,ebreak"])+"\n")
    assert kestrel("debug", image, commands).count(b"ok a0") == n
    print(n, "Clang AMO and CAS cases matched Python integer semantics")


def workers(root):
    start, worker = root/"start.o", root/"worker.o"
    kestrel("obj", DEMO/"start.s", start)
    for arch, mnemonic in (("rv32imac","sc.w"),("rv32imac_zacas","amocas.w")):
        run("clang", *FLAGS, f"-march={arch}", "-c", DEMO/"worker.c", "-o", worker)
        assert mnemonic in run("llvm-objdump", "-d", worker).decode()
        reference = link(root, "ref", [start,worker])
        image = root/"workers.elf"
        kestrel("link", "0x80000000", "_start", image, start, worker)
        run("llvm-objcopy", "-O", "binary", image, root/"workers.bin")
        assert reference == (root/"workers.bin").read_bytes()
        for quantum, seed in [(1,0),(7,0),(88,0),(1,84),(4,311),(8,73),(64,3316)]:
            assert kestrel("cluster", image, "4", "4000", str(quantum), str(seed)) == b"4\n"
        print(arch, "four tickets on seven schedules, load bytes matched LLD")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        words(Path(d))
        cases(Path(d))
        workers(Path(d))
