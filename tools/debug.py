import re
import tempfile
from pathlib import Path
from compressed import compile_compact
from objects import HELLO, compile_c, link
from oracle import kestrel, run


def trace_addresses(root, image, compact, count):
    script = root/"trace.dbg"
    script.write_text(f"until sum_squares\nfinish\ntrace {count}\n")
    output = kestrel("debug", image, script).decode()
    dis = run("llvm-objdump", "-d", "-M", "no-aliases", image).decode()
    ops = {int(pc, 16): op for pc, op in re.findall(r"^([0-9a-f]+):\s+[0-9a-f]+\s+([\w.]+)", dis, re.M)}
    traced = [(int(pc, 16), op) for pc, op in re.findall(r"^\d+  0x([0-9a-f]+)(?: <[^>]+>)?  ([\w.]+)", output, re.M)]
    assert len(traced) == count
    for pc, op in traced:
        assert ops[pc] == op, (pc, ops[pc], op)
    assert sum(op == "mul" for _, op in traced) == 4
    assert sum(op.startswith("c.") for _, op in traced) == (count-4 if compact else 0)
    assert [int(v,16) for v in re.findall(r" read .*?value=0x(\w+)",output)] == [3,5,7,11]


def check(root, compact):
    count = 29 if compact else 28
    src = "tiny.s" if compact else "start.s"
    compile_code = compile_compact if compact else compile_c
    main, start = root/"main.o", root/"start.o"
    compile_code(HELLO/"main.c", main)
    kestrel("obj", HELLO/src, start)
    link(root, "lld", [start, main])
    own = root/"debug.elf"
    kestrel("link", "0x80000000", "_start", own, start, main)
    for image in [own, root/"lld.elf"]:
        output = kestrel("debug", image, HELLO/"check.dbg")
        assert b"<main>" in output
        assert f"profile retired={count}".encode() in output and b"reads=4 writes=0" in output
        assert b"watch write 0x10000000 size=1 value=0x00000053" in output
        trace_addresses(root, image, compact, count)
        print(src, image.name, "checked traced PCs, inline assertions, watchpoint and profile")
    failure = root/"failure.dbg"
    failure.write_text("continue\nexpect a0,1\n")
    kestrel("debug", own, failure, expected=2)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        for compact in (False, True):
            check(Path(d), compact)
