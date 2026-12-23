# Linking firmware

`kestrel link` takes assembly, ELF objects and static libraries in any mix and writes an ELF executable. `run`, `debug` and `bench` accept the same inputs and link in memory.

```sh
kestrel link -o build/checksum.elf examples/checksum.s
kestrel link --map examples/checksum.s
kestrel segments build/checksum.elf
```

`--map` prints where every section and symbol went. Code comes first, then constants, initialised data and zeroed data. The first byte is at `--base`, 0x80000000 unless you say otherwise, and execution starts at `--entry`, normally `_start`. `--flat` writes the bare bytes without ELF.

## C

Compile with Clang for RV32 and leave relaxation off.

```sh
clang --target=riscv32 -march=rv32im -mabi=ilp32 -mno-relax -ffreestanding -Os -g \
    -fdebug-compilation-dir=. -c examples/hello/main.c -o build/main.o
kestrel link -g -o build/hello.elf examples/hello/start.s build/main.o
kestrel run build/hello.elf
```

This prints `Sum of squares = 204`. [start.s](../examples/hello/start.s) sets the stack pointer, calls `main` and stops at `ebreak`. `-g` keeps the source lines of both files for [the debugger](debug.md) and for coverage. Paths are kept as the compiler wrote them, so look at them before you hand out a debug build.

Inputs have to be RV32 with the ilp32 ABI: no floating point registers, no thread-local or common storage. `kestrel inspect` shows the sections, symbols and relocations of an ELF file.

## Libraries

```sh
kestrel asm examples/hello/start.s -o build/start.o
kestrel ar create build/firmware.a build/main.o build/start.o
kestrel ar list build/firmware.a
kestrel link --map build/firmware.a
```

A member is pulled in when it defines a symbol that is still missing, and the map says which symbol that was. The first library that has it wins. A symbol that is only weakly wanted pulls in nothing. GNU and BSD archives are read, thin archives are not. Archives that Kestrel writes contain no dates or user names, so the same members give the same file.

## Leaving out what is not used

```sh
kestrel link --map --gc-sections examples/prune.s
kestrel link --map --gc-sections --keep monitor examples/prune.s
```

`--gc-sections` drops every section that cannot be reached from the entry, from a section marked `R` or from a symbol named with `--keep`. It follows relocations. A jump to a fixed address, code that falls through into the next section and tables written as plain numbers are invisible to it, so keep those by name. Compile C with `-ffunction-sections -fdata-sections`.

## Flash and RAM

A board file says where flash and RAM are and how much stack to keep free, as in [sparrow.board](../examples/board/sparrow.board):

```text
flash 0x08000000,256K
ram 0x20000000,64K
stack 4K
entry _start
```

With `--board` the linker puts code and the first values of variables in flash, gives the variables their addresses in RAM, and refuses a program that does not fit.

```sh
clang --target=riscv32 -march=rv32im -mabi=ilp32 -mno-relax -ffreestanding -Os \
    -c examples/board/main.c -o build/alerts.o
kestrel link --map -b examples/board/sparrow.board examples/board/boot.s build/alerts.o
kestrel link -b examples/board/sparrow.board -o build/alerts.elf examples/board/boot.s build/alerts.o
kestrel run -b examples/board/sparrow.board build/alerts.elf
```

It prints `alerts=4 total=449`. With `-b` the simulator starts cold: flash holds the program, unused flash reads as 0xff, and RAM is filled with 0xa5, so code that forgets to initialise something fails here and not on your desk. [boot.s](../examples/board/boot.s) copies the variables and clears the rest with these symbols:

| Symbol | Meaning |
| --- | --- |
| `__data_load`, `__data_start`, `__data_end` | First values in flash, and where they belong in RAM |
| `__bss_start`, `__bss_end` | Memory to clear |
| `__stack_top`, `__stack_limit` | The reserved stack |
| `__heap_start`, `__heap_end` | What is left in between |
| `__flash_end` | End of the program in flash |

## Files for programmers

```sh
kestrel convert -f ihex build/alerts.elf -o build/alerts.hex
kestrel convert -f srec build/alerts.hex -o build/alerts.srec
kestrel image build/alerts.srec
kestrel compare build/alerts.elf build/alerts.srec
kestrel run -b examples/board/sparrow.board --isa rv32im build/alerts.srec
```

`convert` goes between ELF, Intel HEX, Motorola S-records and bare bytes (`-f bin`, gaps filled with `--fill`, 255 unless you say otherwise). `compare` checks every programmed address and the entry, no matter how the records are split. HEX and S-records do not say which instruction set they need, so `run` wants `--isa`.

## Limits

An image is at most 16 MiB. There are no linker scripts, no dynamic linking and no relaxation, except that alignment pads from Clang are trimmed as LLD does it.
