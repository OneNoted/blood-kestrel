from pathlib import Path
from objects import HELLO, compile_c
from oracle import kestrel


def build(root):
    root.mkdir(exist_ok=True)
    startup = root/"start.o"
    main = root/"main.o"
    image = root/"hello.elf"
    kestrel("obj",HELLO/"start.s",startup)
    compile_c(HELLO/"main.c",main)
    kestrel("link","0x80000000","_start",image,startup,main)
    return image


if __name__ == "__main__":
    image = build(Path("build"))
    output = kestrel("run",image)
    assert output == b"Sum of squares = 204\n"
    print(output.decode(),end="")
