import tempfile
from pathlib import Path
from objects import compile_c, link
from oracle import kestrel


def check(root, src, expected):
    original, expanded = root/"banner.s", root/"expanded.s"
    original.write_text(src)
    expanded.write_bytes(kestrel("expand", original))
    text = expanded.read_text()
    assert ".macro" not in text and ".rept" not in text and ".irpc" not in text
    variants = []
    for path in [original, expanded]:
        for assembler in ("llvm", "kestrel"):
            obj = root/f"{assembler}.o"
            if assembler == "llvm":
                compile_c(path, obj)
            else:
                kestrel("obj", path, obj)
            variants.append(link(root, "linked", [obj]))
            assert kestrel("run", root/"linked.elf") == expected
    assert len(set(variants)) == 1
    print(len(variants[0]), "bytes matched for original and expanded sources:", expected.strip().decode())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        text = Path("examples/banner.s").read_text()
        check(Path(d), text, b"BOOT 123...42\n")
        check(Path(d), text.replace("DIAGNOSTICS,1", "DIAGNOSTICS,0"), b"BOOT -42\n")
