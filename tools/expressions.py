import random
import tempfile
from pathlib import Path
from objects import compile_c, link
from oracle import kestrel, run


def expressions():
    rng = random.Random(2613)
    for _ in range(40):
        a,b,c = (rng.randrange(1,16) for _ in range(3))
        yield f"{a} + {b} << {c}"
        yield f"{a} | {b} & {c}"
        yield f"{a} + {b} & {c}"
        yield f"({a} << {b}) ^ ({c} * 5)"
        yield f"(({a} + {b}) * {c}) / {a}"
        yield f"({a} << {b}) % {c}"
        yield f"(({a} + {b}) << {c}) >> {a}"


def main():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        source = root/"words.s"
        ref, own = root/"ref.o", root/"own.o"
        raw = root/"words.bin"
        lines = list(expressions())
        source.write_text("".join(f".word {x}\n" for x in lines))
        compile_c(source, ref)
        run("llvm-objcopy", "-O", "binary", ref, raw)
        reference = raw.read_bytes()
        kestrel("asm", source, raw)
        assert reference == raw.read_bytes()
        source = Path("examples/dispatch.s")
        compile_c(source, ref)
        kestrel("obj", source, own)
        expected = link(root, "ref", [ref])
        assert link(root, "own", [own]) == expected
        elf = root/"dispatch.elf"
        kestrel("link", "0x80000000", "_start", elf, own)
        for binary in [elf, root/"ref.elf", root/"own.elf"]:
            assert kestrel("run", binary) == b"OK!\n"
        print(len(lines), "LLVM expression fields and three linked jump table runs matched")


if __name__ == "__main__":
    main()
