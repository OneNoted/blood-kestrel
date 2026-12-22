import tempfile
from pathlib import Path
from oracle import kestrel, run


def check(root, src, base):
    obj = root/"test.o"
    elf = root/"test.elf"
    binary = root/"lld.bin"
    script = root/"layout.ld"
    script.write_text(f"""SECTIONS {{
      . = {base};
      .text : {{ *(.text) }}
      .rodata : {{ *(.rodata) }}
      .data : {{ *(.data) }}
      .bss : {{ *(.bss) }}
    }}""")
    run("clang","--target=riscv32","-march=rv32im","-mno-relax","-c",src,"-o",obj)
    run("ld.lld","--no-relax","-T",script,obj,"-o",elf)
    run("llvm-objcopy","-O","binary",elf,binary)
    actual = root/"asm.bin"
    kestrel("asm",src,actual,hex(base))
    expected = binary.read_bytes()
    assert actual.read_bytes() == expected, (actual.read_bytes().hex(), expected.hex())
    symbols = run("llvm-nm","-n",elf).decode().splitlines()
    addresses = {s.split()[-1]: int(s.split()[0],16) for s in symbols}
    for item in kestrel("map",src,hex(base)).decode().splitlines():
        value, section, scope, name = item.split()
        assert int(value,16) == addresses[name], (item,addresses)
    print(f"{src.name} at {base:#x} matched LLD bytes and symbol addresses")


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    source = root/"boundary.s"
    source.write_text(""".globl _start
_start:
    la a0, edge
    call after
    tail _start
after:
    li a0, -2049
    ret
.data
    .space 2012
edge:
    .byte 0xab, -1
    .half 0x1234
    .word edge-3
""")
    for base in (0x1000,0x80000000):
        check(root,Path("examples/checksum.s"),base)
        check(root,source,base)
