import random
import struct
import subprocess
import tempfile
from pathlib import Path
from hello import build
from objects import HELLO, compile_c
from oracle import kestrel, run


MASK = (1<<32)-1


def signed(v):
    return v if v < (1<<31) else v-(1<<32)


def results(x,y):
    a,b = signed(x),signed(y)
    q = (-1 if a*b < 0 else 1)*(abs(a)//abs(b)) if b else -1
    return {
        "add":x+y,"sub":x-y,"sll":x<<(y%32),"srl":x>>(y%32),"sra":a>>(y%32),
        "and":x&y,"or":x|y,"xor":x^y,"slt":a<b,"sltu":x<y,
        "mul":x*y,"mulh":(a*b)>>32,"mulhu":(x*y)>>32,"mulhsu":(a*y)>>32,
        "div":q,"divu":x//y if y else -1,"rem":a-q*b,"remu":x%y if y else x,
    }


def arithmetic(root):
    rng = random.Random(801)
    edges = [0,1,31,32,0x7fffffff,0x80000000,0xffffffff]
    pairs = [(x,y) for x in edges for y in edges]
    pairs += [(rng.getrandbits(32),rng.getrandbits(32)) for _ in range(32)]
    expected = bytearray()
    lines = [".globl _start", "_start:", "li t0,0x10000000"]
    for x,y in pairs:
        lines.extend([f"li t1,{signed(x)}",f"li t2,{signed(y)}"])
        for name,value in results(x,y).items():
            lines.append(f"{name} t3,t1,t2")
            for i in range(4):
                if i:
                    lines.append("srli t3,t3,8")
                lines.append("sb t3,0(t0)")
            expected.extend(struct.pack("<I",value&MASK))
    lines.append("ebreak")
    source = root/"ops.s"
    source.write_text("\n".join(lines)+"\n")
    obj = root/"ops.o"
    image = root/"ops.elf"
    compile_c(source,obj)
    run("ld.lld","--no-relax","-Ttext=0x80000000",obj,"-o",image)
    actual = kestrel("run",image,"20000")
    assert len(actual) == len(expected)
    for i,(a,b) in enumerate(zip(actual,expected)):
        assert a == b,(i,a,b)
    print(len(expected)//4,"RV32IM arithmetic results matched the integer model")


def mixed(root):
    image = build(root)
    other = root/"lld.elf"
    run("ld.lld","--no-relax","-T",HELLO/"memory.ld",root/"start.o",root/"main.o","-o",other)
    for path in [image,other]:
        proc = subprocess.run(["transfusion","run","--","run",path,"10000"],capture_output=True,timeout=10)
        assert proc.returncode == 0 and proc.stdout == b"Sum of squares = 204\n",proc
        assert b"breakpoint" in proc.stderr and b"a0=0x00000000" in proc.stderr,proc.stderr
        assert kestrel("run",path,"5",expected=3) == b""
    print("Both ELF linkers reached the same serial text and return register")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        mixed(Path(d))
        arithmetic(Path(d))
