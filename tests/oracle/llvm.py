import random
import subprocess
import sys
import tempfile
from pathlib import Path

KESTREL = Path("build/kestrel").resolve()
EXAMPLES = Path("examples")
BOARD = EXAMPLES / "board"
TARGET = ("--target=riscv32", "-mabi=ilp32", "-mno-relax", "-ffreestanding", "-Os", "-fdebug-compilation-dir=.")
FLAT = """ENTRY(_start)
SECTIONS {
  . = 0x80000000;
  .text : { *(.text .text.*) }
  .rodata : { *(.rodata .rodata.* .srodata .srodata.*) }
  .data : { *(.data .data.* .sdata .sdata.*) }
  .bss : { *(.bss .bss.* .sbss .sbss.*) }
}
"""


def run(*args, status=0):
    done = subprocess.run([str(a) for a in args], capture_output=True, timeout=60)
    if done.returncode != status:
        raise SystemExit(f"{args}\nstatus {done.returncode}\n{done.stderr.decode()}")
    return done.stdout


def kestrel(*args, status=0):
    return run(KESTREL, *args, status=status)


def clang(source, out, arch, *flags):
    run("clang", *TARGET, f"-march={arch}", *flags, "-c", source, "-o", out)
    return out


def flat(elf):
    out = elf.with_suffix(".flat")
    run("llvm-objcopy", "-O", "binary", elf, out)
    return out.read_bytes()


def lld(root, objects, script=None, *flags):
    if script is None:
        script = root / "flat.ld"
        script.write_text(FLAT)
    out = root / "lld.elf"
    run("ld.lld", "--no-relax", "-O0", *flags, "-T", script, *objects, "-o", out)
    return out


def link(root, objects, *flags):
    out = root / "kestrel.elf"
    kestrel("link", *flags, "-o", out, *objects)
    return out


def rows(elf):
    previous, found = None, []
    for line in run("llvm-dwarfdump", "--debug-line", elf).decode().splitlines():
        if not line.startswith("0x"):
            continue
        address, number, column, *_ = line.split()
        pc = int(address, 16)
        if previous and pc > previous[0]:
            found.append((*previous, pc))
        previous = None if "end_sequence" in line else (pc, int(number), int(column), "is_stmt" in line)
    return found


def corpus(rng):
    reg = lambda: f"x{rng.randrange(32)}"
    low = lambda: f"x{rng.randrange(8, 16)}"
    some = lambda: f"x{rng.randrange(1, 32)}"
    for _ in range(12):
        for op in "add sub sll slt sltu xor srl sra or and mul mulh mulhsu mulhu div divu rem remu".split():
            yield f"{op} {reg()}, {reg()}, {reg()}"
        for op in "addi slti sltiu xori ori andi".split():
            yield f"{op} {reg()}, {reg()}, {rng.randrange(-2048, 2048)}"
        for op in "slli srli srai".split():
            yield f"{op} {reg()}, {reg()}, {rng.randrange(32)}"
        for op in "lui auipc".split():
            yield f"{op} {reg()}, {rng.randrange(1 << 20)}"
        for op in "lb lh lw lbu lhu sb sh sw jalr".split():
            yield f"{op} {reg()}, {rng.randrange(-2048, 2048)}({reg()})"
        for op in "beq bne blt bge bltu bgeu".split():
            yield f"{op} {reg()}, {reg()}, {2 * rng.randrange(-2048, 2048)}"
        yield f"jal {reg()}, {2 * rng.randrange(-524288, 524288)}"
        yield f"fence {rng.choice(['r', 'w', 'rw', 'iorw'])}, {rng.choice(['r', 'w', 'rw', 'iorw'])}"
        for op in "csrrw csrrs csrrc".split():
            yield f"{op} {reg()}, {rng.randrange(4096)}, {reg()}"
            yield f"{op}i {reg()}, {rng.randrange(4096)}, {rng.randrange(32)}"
        for order in ("", ".aq", ".rl", ".aqrl"):
            yield f"lr.w{order} {reg()}, ({reg()})"
            yield f"sc.w{order} {reg()}, {reg()}, ({reg()})"
            for op in "add swap xor or and min max minu maxu cas".split():
                yield f"amo{op}.{rng.choice('bhw')}{order} {reg()}, {reg()}, ({reg()})"
            yield f"amocas.d{order} x{2 * rng.randrange(16)}, x{2 * rng.randrange(16)}, ({reg()})"
        for op in ("jr", "jalr"):
            yield f"c.{op} {some()}"
        for op in ("add", "mv"):
            yield f"c.{op} {some()}, {some()}"
        for op in ("sub", "xor", "or", "and"):
            yield f"c.{op} {low()}, {low()}"
        for op in ("lw", "sw"):
            yield f"c.{op} {low()}, {4 * rng.randrange(32)}({low()})"
            yield f"c.{op}sp {some()}, {4 * rng.randrange(64)}(x2)"
        for op in ("srli", "srai"):
            yield f"c.{op} {low()}, {rng.randrange(1, 32)}"
        yield f"c.slli {some()}, {rng.randrange(1, 32)}"
        yield f"c.addi4spn {low()}, x2, {4 * rng.randrange(1, 256)}"
        yield f"c.addi16sp x2, {16 * (rng.randrange(-32, 32) or 1)}"
        yield f"c.addi {some()}, {rng.randrange(-32, 32) or 1}"
        yield f"c.andi {low()}, {rng.randrange(-32, 32)}"
        yield f"c.li {some()}, {rng.randrange(-32, 32)}"
        yield f"c.lui {low()}, {(rng.randrange(-32, 32) or 1) & 0xfffff}"
        for op in ("beqz", "bnez"):
            yield f"c.{op} {low()}, {2 * rng.randrange(-128, 128)}"
        for op in ("j", "jal"):
            yield f"c.{op} {2 * rng.randrange(-1024, 1024)}"
    yield from ("ecall", "ebreak", "fence.i", "mret", "wfi", "c.nop", "c.ebreak")


def check_instructions(root):
    lines = list(corpus(random.Random(49012)))
    source, own = root / "words.s", root / "words.bin"
    source.write_text("\n".join(lines) + "\n")
    kestrel("link", "--flat", "-o", own, source)
    words = own.read_bytes()
    explicit = root / "explicit.s"
    explicit.write_text("".join(f".option {'rvc' if line.startswith('c.') else 'norvc'}\n{line}\n" for line in lines))
    reference = clang(explicit, root / "words.o", "rv32imac_zicsr_zifencei_zabha_zacas")
    run("llvm-objcopy", "--only-section=.text", "-O", "binary", reference, root / "words.ref")
    assert words == (root / "words.ref").read_bytes()
    assert kestrel("dis", own).decode().splitlines() == lines
    return f"{len(lines)} instructions, both ways"


def check_expressions(root):
    rng = random.Random(2613)
    shapes = ("{} + {} << {}", "{} | {} & {}", "{} + {} & {}", "({} << {}) ^ ({} * 5)", "(({} + {}) * {}) / 3", "({} << {}) % {}")
    source = root / "words.s"
    lines = [f".word {rng.choice(shapes).format(*(rng.randrange(1, 16) for _ in range(3)))}" for _ in range(300)]
    source.write_text("\n".join([".data", *lines]) + "\n")
    kestrel("link", "--flat", "-o", root / "own.bin", source)
    assert (root / "own.bin").read_bytes() == flat(clang(source, root / "words.o", "rv32im"))
    return f"{len(lines)} expressions"


def check_links(root):
    main = clang(EXAMPLES / "hello/main.c", root / "main.o", "rv32im")
    small = clang(EXAMPLES / "hello/main.c", root / "small.o", "rv32imc")
    worker = clang(EXAMPLES / "tickets/worker.c", root / "worker.o", "rv32imac")
    count = 0
    for source, objects in [
        ("hello/start.s", [main]), ("hello/tiny.s", [small]), ("checksum.s", []), ("dispatch.s", []), ("banner.s", []),
        ("prune.s", []), ("pulse/main.s", []), ("beacon/beacon.s", []), ("tickets/start.s", [worker]),
    ]:
        source = EXAMPLES / source
        own = root / "own.o"
        kestrel("asm", source, "-o", own)
        reference = clang(source, root / "reference.o", "rv32imac_zicsr")
        for first in (own, reference):
            expected = flat(lld(root, [first, *objects]))
            assert flat(link(root, [first, *objects])) == expected, source
            library = root / "library.a"
            library.unlink(missing_ok=True)
            run("llvm-ar", ("--format=gnu", "--format=bsd")[count % 2], "rcs", library, first, *objects)
            assert flat(link(root, [library])) == flat(lld(root, [library])), source
            count += 1
    return f"{count} programs and as many archives link to the bytes of LLD"


def check_board(root):
    boot = root / "boot.o"
    kestrel("asm", "-g", BOARD / "boot.s", "-o", boot)
    code = root / "sections.c"
    code.write_text((BOARD / "main.c").read_text() + """
volatile unsigned char dead[65536];
extern void unused_dependency(void);
void dormant(void) { dead[5] = 3; unused_dependency(); }
""")
    for arch in ("rv32im", "rv32imc"):
        main = clang(code, root / "main.o", arch, "-ffunction-sections", "-fdata-sections")
        kestrel("link", "-b", BOARD / "sparrow.board", "-o", root / "big.elf", boot, main, status=2)
        own = link(root, [boot, main], "-b", BOARD / "sparrow.board", "--gc-sections")
        other = lld(root, [boot, main], BOARD / "memory.ld", "--gc-sections")
        kestrel("compare", own, other)
        names = [{line for line in run("llvm-nm", elf).decode().splitlines() if " __" in line} for elf in (own, other)]
        assert {n.split()[2]: n.split()[0] for n in names[0]} == {n.split()[2]: n.split()[0] for n in names[1]}
        for elf in (own, other):
            assert kestrel("run", "-b", BOARD / "sparrow.board", elf) == b"alerts=4 total=449\n"
    return "two board images, their symbols and cold starts"


def check_images(root):
    elf = link(root, [BOARD / "boot.s", clang(BOARD / "main.c", root / "main.o", "rv32im")], "-b", BOARD / "sparrow.board")
    for form, tool in (("ihex", "llvm-objcopy"), ("srec", "objcopy")):
        theirs, ours, back = root / f"theirs.{form}", root / f"ours.{form}", root / "back.bin"
        source = ("-I", "elf32-little") if tool == "objcopy" else ()
        run(tool, *source, "-O", form, elf, theirs)
        kestrel("compare", elf, theirs)
        kestrel("convert", "-f", form, elf, "-o", ours)
        run(tool, "-I", form, "-O", "binary", ours, back)
        assert back.read_bytes() == flat(elf)
    return "Intel HEX with LLVM and S-records with GNU objcopy"


def check_lines(root):
    count = 0
    for version in (2, 3, 4, 5):
        for relax in ("-mno-relax", "-mrelax"):
            main = clang(EXAMPLES / "hello/main.c", root / "main.o", "rv32imc", f"-gdwarf-{version}", relax, "-ffunction-sections")
            start = root / "start.o"
            kestrel("asm", "-g", EXAMPLES / "hello/start.s", "-o", start)
            own = link(root, [start, main], "-g", "--gc-sections")
            other = lld(root, [start, main], None, "--gc-sections")
            run("llvm-dwarfdump", "--verify", own)
            assert rows(own) and rows(own) == rows(other) and flat(own) == flat(other)
            assert len(kestrel("lines", other).splitlines()) == len(rows(other))
            count += len(rows(own))
    return f"{count} line table rows, DWARF 2 to 5"


def check_alignment(root):
    for arch in ("rv32im", "rv32imc"):
        code = [".option relax", ".globl _start", ".type _start,@function", "_start:", "call finish"]
        for i, size in enumerate([8, 16, 8, 32, 4, 64, 16, 32, 8, 64]):
            code += ["c.nop" if arch.endswith("c") else "nop"] * (i % 5) + [f".balign {size}", f"p{i}:", "addi a0,a0,1"]
        code += ["ebreak", ".size _start,.-_start", "finish:", "li a0,32", "ret", ".data", ".word p0,p2,p4,p6,p8,finish"]
        source = root / "align.s"
        source.write_text("\n".join(code) + "\n")
        padded = clang(source, root / "align.o", arch, "-mrelax", "-g")
        own, other = link(root, [padded], "-g"), lld(root, [padded])
        assert flat(own) == flat(other) and rows(own) == rows(other)
        script = root / "check.dbg"
        script.write_text("continue\nexpect stop,ebreak\nexpect a0,42\n")
        kestrel("debug", own, script)
    return "relaxed alignment pads in full and compact code"


def check_demos(root):
    hello = EXAMPLES / "hello"
    count = 0
    for start, arch in (("start.s", "rv32im"), ("tiny.s", "rv32imc")):
        elf = link(root, [hello / start, clang(hello / "main.c", root / "main.o", arch, "-g")], "-g")
        scripts = ("check", "source", "mixed") if start == "start.s" else ("check", "source")
        for script in scripts:
            kestrel("debug", elf, hello / f"{script}.dbg")
            count += 1
    board = ("-b", BOARD / "sparrow.board")
    alerts = link(root, [BOARD / "boot.s", clang(BOARD / "main.c", root / "main.o", "rv32im")], *board)
    kestrel("debug", *board, alerts, BOARD / "check.dbg")
    gallery = EXAMPLES / "gallery"
    panel = clang(gallery / "panel.c", root / "panel.o", "rv32imc_zicsr", "-g", "-ffunction-sections")
    elf = link(root, [BOARD / "boot.s", gallery / "listen.s", panel], "-g", "--gc-sections", *board)
    kestrel("debug", *board, elf, gallery / "demo.dbg")
    plans = (gallery / "spin.bench", gallery / "lock.bench")
    assert kestrel("bench", *board, elf, *plans) == b".><>..?L!."
    assert kestrel("bench", EXAMPLES / "beacon/beacon.s", EXAMPLES / "beacon/button.bench") == b"?+!-.\n"
    return f"{count + 2} debugger scripts and 3 bench plans"


CHECKS = (check_instructions, check_expressions, check_links, check_board, check_images, check_lines, check_alignment, check_demos)

if __name__ == "__main__":
    for check in CHECKS:
        if len(sys.argv) > 1 and sys.argv[1] not in check.__name__:
            continue
        with tempfile.TemporaryDirectory() as folder:
            print(f"{check.__name__.removeprefix('check_')}: {check(Path(folder))}", flush=True)
