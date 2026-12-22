import subprocess
import tempfile
from pathlib import Path
from oracle import kestrel, run


SOURCE = Path("examples/pulse/main.s")
MESSAGE = Path("examples/pulse/message.bin")


def build(root):
    root.mkdir(exist_ok=True)
    obj, elf = root/"pulse.o",root/"pulse.elf"
    kestrel("obj",SOURCE,obj)
    kestrel("link","0x80000000","_start",elf,obj)
    return elf


def verify(elf, file):
    args = ["transfusion","run","--","run",elf,"800",file]
    p = subprocess.run(args,capture_output=True,timeout=10)
    assert p.returncode == 0, p.stderr
    assert b"a0=0x00000000" in p.stderr, p.stderr
    assert p.stdout == file.read_bytes()+b":....\n",p.stdout


def main():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        ours = build(root)
        refobj = root/"ref.o"
        refelf = root/"ref.elf"
        run("clang","--target=riscv32","-march=rv32im_zicsr","-mno-relax","-c",SOURCE,"-o",refobj)
        run("ld.lld","--no-relax","-Ttext=0x80000000",refobj,"-o",refelf)
        for elf in (ours,refelf):
            verify(elf,MESSAGE)
            for data in (b"",bytes([0,10,128,255]),b"abcdefghij"):
                file = root/"rx"
                file.write_bytes(data)
                verify(elf,file)
        print("Kestrel and Clang programs echoed all UART inputs before software and timer events")


if __name__ == "__main__":
    main()
