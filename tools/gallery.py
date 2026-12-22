from pathlib import Path
from objects import FLAGS
from oracle import kestrel, run


BOARD = Path("examples/board")
CONFIG = BOARD/"sparrow.board"
DEMO = Path("examples/gallery")
PLANS = [DEMO/"spin.bench", DEMO/"lock.bench"]


def build(root):
    root.mkdir(exist_ok=True, parents=True)
    boot, listen, main = root/"boot.o", root/"listen.o", root/"panel.o"
    firmware = root/"gallery.elf"
    kestrel("obj", BOARD/"boot.s", boot, "--debug-lines")
    kestrel("obj", DEMO/"listen.s", listen, "--debug-lines")
    run("clang", *FLAGS, "-march=rv32imc_zicsr", "-g", "-fdebug-compilation-dir=.",
        "-ffunction-sections", "-c", DEMO/"panel.c", "-o", main)
    kestrel("flash", CONFIG, firmware, "--gc-sections", "--debug-lines", boot, listen, main)
    kestrel("convert", "ihex", firmware, root/"gallery.hex")
    return firmware


def exercise(root):
    firmware = build(root)
    session = kestrel("debug-reset", CONFIG, firmware, DEMO/"demo.dbg").decode()
    (root/"session.txt").write_text(session)
    print(session)
    for plan in PLANS:
        transcript = kestrel("bench-reset", CONFIG, firmware, plan, root/f"{plan.stem}.vcd")
        print(plan.name, transcript.decode())
    print(kestrel("cover-reset", CONFIG, firmware, root/"gallery.info", "--misses", *PLANS).decode())
    print("Firmware, debug log, waveforms and coverage in", root)


if __name__ == "__main__":
    exercise(Path("build/gallery"))
