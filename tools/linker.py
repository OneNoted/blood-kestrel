import struct
import tempfile
from pathlib import Path
from objects import compile_c, link, HELLO
from oracle import kestrel, run


BASE = 0x80000000


def compare(root, inputs):
    executable = root/"kestrel.elf"
    binary = root/"flat.bin"
    expected = link(root,"lld",inputs)
    kestrel("link-bin",hex(BASE),binary,*inputs)
    assert binary.read_bytes() == expected
    kestrel("link",hex(BASE),"_start",executable,*inputs)
    run("llvm-objcopy","-O","binary",executable,binary)
    assert binary.read_bytes() == expected
    data = executable.read_bytes()
    assert data[:7] == b"\x7fELF\x01\x01\x01"
    kind,machine,version,entry,offset = struct.unpack_from("<HHIII",data,16)
    assert (kind,machine,version,entry) == (2,243,1,BASE)
    step,count = struct.unpack_from("<HH",data,42)
    end = BASE
    for i in range(count):
        tag,pos,addr,physical,size,memory,flags,align = struct.unpack_from("<8I",data,offset+i*step)
        assert tag == 1 and addr == physical and size <= memory
        assert addr >= end and pos % align == addr % align
        assert flags in (4,5,6)
        end = addr+memory
        assert data[pos:pos+size] == expected[addr-BASE:addr-BASE+size]
    info = run("llvm-readelf","-l","-s",executable)
    assert b"_start" in info and b"LOAD" in info
    print(" + ".join(path.name for path in inputs),len(expected),"bytes identical to LLD and",count,"load segments checked")


def main():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        start, main = root/"start.o",root/"main.o"
        compile_c(HELLO/"main.c",main)
        kestrel("obj",HELLO/"start.s",start)
        compare(root,[start,main])
        compile_c(HELLO/"start.s",start)
        compare(root,[start,main])
        kestrel("obj","examples/checksum.s",start)
        compare(root,[start])
        cross = root/"cross.s"
        cross.write_text(""".globl _start
_start:
    call external
    lui t0,%hi(dest)
    lw a0,%lo(dest)(t0)
    sw a1,%lo(dest+4)(t0)
here:
    auipc t1,%pcrel_hi(dest)
    sw a0,%pcrel_lo(here)(t1)
    ret
.data
    .word external-4
""")
        lib = root/"lib.s"
        lib.write_text(""".global external,dest
external:
    addi a0,a0,1
    ret
.data
    .space 2016
dest:
    .word 123, 456
""")
        compile_c(cross,start)
        kestrel("obj",lib,main)
        compare(root,[start,main])
        destination = root/"existing.elf"
        destination.write_bytes(b"untouched")
        for objects in ([start],[start,main,main],[main]):
            kestrel("link",hex(BASE),"_start",destination,*objects,expected=2)
            assert destination.read_bytes() == b"untouched"
        print("Unresolved references, duplicate exports and missing entries preserved output")


if __name__ == "__main__":
    main()
