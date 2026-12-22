import tempfile
from pathlib import Path
from board import CONFIG, DEMO
from objects import FLAGS, HELLO
from oracle import kestrel, run


def compare_flat(root, obj, keep):
    elf, lld = root/"gc.elf", root/"lld.elf"
    extra = ["--keep=monitor"] if keep else []
    lld_extra = ["-u", "monitor"] if keep else []
    args = ["0x80000000", "_start"]
    kestrel("link", *args, elf, "--gc-sections", *extra, obj)
    trace = kestrel("link-trace", *args, "--gc-sections", *extra, obj)
    assert b".bss.unused size 1024" in trace and b"discard " in trace
    run("ld.lld", "--no-relax", "--gc-sections", *lld_extra, "-T", HELLO/"memory.ld", obj, "-o", lld)
    for image in [elf, lld]:
        run("llvm-objcopy", "-O", "binary", image, image.with_suffix(".bin"))
        names = run("llvm-nm", image)
        assert b"interrupt" in names and b"unused" not in names
        assert (b"monitor" in names) == keep
        assert kestrel("run", image) == b"active\n"
    binary = elf.with_suffix(".bin").read_bytes()
    assert binary == lld.with_suffix(".bin").read_bytes()
    kestrel("link-bin", args[0], root/"flat.bin", "--gc-sections", "--keep=_start", *extra, obj)
    assert binary == (root/"flat.bin").read_bytes()
    print(obj.name, "keep monitor", keep, len(binary), "live bytes match LLD")


def check_cold(root):
    boot, main = root/"boot.o", root/"main.o"
    kestrel("obj", DEMO/"boot.s", boot)
    code = root/"sections.c"
    code.write_text((DEMO/"main.c").read_text() + """
volatile unsigned char dead[65536];
extern void unused_dependency(void);
void dormant(void) { dead[5] = 3; unused_dependency(); }
""")
    run("clang", *FLAGS, "-ffunction-sections", "-fdata-sections", "-c", code, "-o", main)
    kestrel("flash", CONFIG, root/"too-big.elf", boot, main, expected=2)
    elf, lld = root/"cold.elf", root/"lld.elf"
    kestrel("flash", CONFIG, elf, "--gc-sections", boot, main)
    run("ld.lld", "--no-relax", "-O0", "--gc-sections", "-T", DEMO/"memory.ld", boot, main, "-o", lld)
    for image in [elf, lld]:
        assert kestrel("reset", CONFIG, image, "2000") == b"alerts=4 total=449\n"
    kestrel("compare", elf, lld)
    print("Clang sections recovered 64 KiB of static RAM and discarded an unresolved dead call")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        source = Path("examples/prune.s")
        kestrel("obj", source, root/"own.o")
        run("clang", *FLAGS, "-c", source, "-o", root/"clang.o")
        for obj in [root/"own.o", root/"clang.o"]:
            for keep in [False, True]:
                compare_flat(root, obj, keep)
        check_cold(root)
