# Kestrel

A RISC-V assembler, linker, simulator and debugger for small 32-bit firmware, in your browser or in one program for the terminal.

**[Try it in the browser](https://onenoted.github.io/blood-kestrel/)** | [Guides](#guides) | [Releases](https://github.com/OneNoted/blood-kestrel/releases/latest) | [![CI](https://github.com/OneNoted/blood-kestrel/actions/workflows/ci.yml/badge.svg)](https://github.com/OneNoted/blood-kestrel/actions/workflows/ci.yml)

[![A bird on a yellow LED matrix above a chip with its registers, the assembly program that draws it, and a trace of all pins](site/board.webp)](https://onenoted.github.io/blood-kestrel/)

[hover.s](examples/hover/hover.s) draws this bird by lighting one row of LEDs at a time. Change a digit in the browser and the bird changes. Slow the clock down, step backwards, or hold the button and it dives.

## What you can do

- **Run assembly at once.** `kestrel run examples/banner.s` assembles, links and runs a file with labels, expressions and macros.
- **Test firmware without hardware.** `kestrel bench` presses buttons and sends serial bytes at exact ticks, checks the result, and writes waveforms and coverage. See [bench plans](docs/bench.md).
- **Debug by script or by hand.** Breakpoints, watchpoints on memory and devices, call stack, a trace of the last 256 ticks, stack depth. See [the debugger](docs/debug.md).
- **Link C from Clang with assembly**, with static libraries, flash and RAM sizes from a board file, and Intel HEX or S-records as output. See [linking](docs/linking.md).
- **Try interrupts, PWM and atomics** on a chip with 32 pins, a serial port, a timer and up to 8 harts. See [the simulated chip](docs/machine.md).

## Install

The browser version needs nothing. For the terminal, take a program from the [latest release](https://github.com/OneNoted/blood-kestrel/releases/latest): `kestrel-linux-x86_64.tar.gz`, `kestrel-linux-arm64.tar.gz` or `kestrel-macos-arm64.tar.gz`. The Linux programs need glibc, nothing more.

Or build it. You need Clang and [Blood](https://blood-lang.org):

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh && sh install.sh
export PATH="$HOME/.blood/bin:$PATH"
git clone https://github.com/OneNoted/blood-kestrel
cd blood-kestrel
blood pkg update
mkdir -p build && blood build -o build/kestrel
export PATH="$PWD/build:$PATH"
```

## A first session

```console
$ kestrel run examples/banner.s
BOOT 123...42
breakpoint pc=0x800000f8 retired=68 a0=0x00000000
```

The program ended at its `ebreak` after 68 instructions. Now let a plan press the button of the bird at tick 12,000 and release it at 20,000:

```console
$ kestrel bench examples/hover/hover.s examples/hover/dive.bench --lcov build/hover.info --misses
hovering
diving
hovering
examples/hover/dive.bench: limit ticks=30000 retired=8916 events=3 pins=0x00020180
total lines=51/51 edges=12/12 retired=8916
examples/hover/hover.s lines=51/51 edges=12/12 retired=8916
```

Every line and both sides of every branch ran. And a look inside a checksum routine:

```console
$ printf 'break checksum\ncontinue\nfinish\nregs a0\n' | kestrel debug examples/checksum.s
break at 0x80000020 <checksum>
breakpoint at 0x80000020 <checksum> retired=4 ticks=4
finish at 0x80000010 retired=108 ticks=108
a0=0xedebea4a
```

With [mise](https://mise.jdx.dev) and a Clang that knows RISC-V, `mise run gallery` builds, debugs and measures a motor controller written in C.

## Guides

[The assembler](docs/assembler.md), [linking](docs/linking.md), [the simulated chip](docs/machine.md), [bench plans](docs/bench.md), [the debugger](docs/debug.md), [Kestrel in a web page](docs/web.md), [changes](CHANGELOG.md)

## How it works

Kestrel is written in [Blood](https://blood-lang.org). Every instruction is a value of one enum that decodes, encodes and prints itself. The assembler, the simulator, the disassembler and the debugger all share it, so they cannot disagree. The core has no access to files, clock or network, and the compiler checks that. The same core runs in the terminal and as WebAssembly, where each call takes a whole machine as bytes and returns the next one. That is how the page goes back in time.

| Folder | Contents |
| --- | --- |
| [core/rv](core/rv) | Instructions, registers, encodings |
| [core/asm](core/asm), [core/link](core/link) | Assembler and linker |
| [core/sim](core/sim), [core/bench](core/bench), [core/debug](core/debug) | Chip, bench plans, debugger |
| [core/elf](core/elf), [core/dwarf](core/dwarf), [core/ar](core/ar), [core/image](core/image) | File formats |
| [cli](cli), [web](web), [site](site) | Command line, WebAssembly library, page |

`mise run test` runs the tests. `mise run oracle` compares 1,555 instructions with LLVM in both directions, and linked programs with LLD byte by byte.

## Limits

- Integer code for RV32 only: no floating point, no 64-bit.
- One instruction is one tick. Pipelines and caches are not modelled, so ticks say nothing about the speed of a real part.
- The devices are Kestrel's own. Firmware for a real microcontroller needs that chip's addresses.
- Machine mode only, and memory is sequential. It does not run Linux or programs with system calls.
- Tested on Linux with x86-64. Blood is pre-alpha, and so is this.

## Close relatives

[Firefly](https://github.com/OneNoted/blood-firefly) is a whole 16-bit computer with its own instruction set. [Strata](https://github.com/OneNoted/blood-strata) keeps sensor readings on NOR flash through power cuts. [Hearth](https://github.com/OneNoted/blood-hearth) looks inside WebAssembly the way Kestrel looks inside firmware. They all belong to a [collection of programs in Blood](https://github.com/OneNoted/blood-transfusions-boogaloo).
