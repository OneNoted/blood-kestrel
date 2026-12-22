# Kestrel

Tools for assembling, linking and testing small RISC-V firmware images, written in Blood.

## Build

Install [mise](https://mise.jdx.dev/) and review [mise.toml](mise.toml). Mise builds the pinned [Transfusion](https://github.com/AfkaraLP/transfusion) interpreter once and shares it between projects.

```sh
mise trust
mise install
mise run test
mise run run -- --help
```

## Run firmware

With Clang targeting RV32, run `mise run hello`. Kestrel assembles the startup and arithmetic code, links the C program and runs it. Expect `Sum of squares = 204`. The [simulator guide](docs/releases/v0.5.0.md) covers segment permissions, serial output and machine stops. Check arithmetic and ELF interoperability with `mise run simulator`.

For a complete board project, run `mise run gallery` and follow the [kinetic sculpture guide](examples/gallery/README.md). It builds assembly and C, debugs a GPIO interrupt, and produces an ELF, Intel HEX, waveforms and a [coverage report](docs/releases/v0.18.0.md). Run `mise run coverage` to verify the results against LLVM and the recorded traces.

## From source to words

```sh
mise run run -- encode 'addi a0, zero, -1'
mise run run -- decode 0xfff00513
mise run run -- asm examples/dot.s dot.bin
mise run run -- dis dot.bin
mise run oracle
```

[Dot](examples/dot.s) multiplies two little-endian arrays of 32-bit words. Registers a0 and a1 hold the two addresses. The count arrives in a2. The result wraps modulo 2³² and returns in a0. This first version uses explicit byte offsets relative to the branch instruction. For example, the final branch goes back seven instructions, so its displacement is -28.

## Flat assembler

Write one lowercase RV32I or M instruction per line. Separate operands with commas. A # starts a comment. Register names use x0 through x31 or the integer ABI names including fp. Numbers accept decimal, 0x and 0b. Signed immediates must be in range. LUI and AUIPC take the unsigned upper 20 bits. Write loads, stores and JALR with offset(base). Give JAL an explicit destination. Both jumps and conditional branches take signed even byte displacements. The encoder permits two-byte alignment for systems that implement compressed instructions. On a base RV32I target, a taken transfer must land on a four-byte boundary.

Disassembly prints numeric register names and decimal operands. Invalid input stops at the offending source line or byte offset. The flat format has no header, data annotations, relocation records or entry address. The [image layout guide](docs/releases/v0.2.0.md) covers labels, aliases, data directives and symbol maps. Fence accepts no arguments or two nonempty ordered subsets of iorw. Fence.i is also recognized.

The optional oracle needs Clang with RISC-V support and llvm-objcopy on PATH. It compares binary output against LLVM and reassembles Kestrel’s disassembly with Clang. A fixed seed covers every supported family, including mixed sign products, split branch fields and immediate shifts.

## Layout

```sh
mise run run -- asm examples/checksum.s checksum.bin 0x80000000
mise run run -- map examples/checksum.s 0x80000000
mise run layout
```

The layout check also uses ld.lld and llvm-nm. Disassemble only instruction streams. A flat file with embedded data has no section markers.

## ELF objects

`mise run run -- obj examples/hello/start.s start.o` emits a RISC-V ELF32 object. Follow the [mixed-language example](docs/releases/v0.3.0.md) to link a freestanding C program with LLD. Run `mise run objects` to compare the resulting load bytes against Clang assembly.

## Linking

The [static linker guide](docs/releases/v0.4.0.md) builds the same example with Kestrel and shows how to inspect ELF symbols, preview placement and choose between executable ELF and flat output. Run `mise run linker` for direct comparisons with LLD.

## Machine interrupts

Run `mise run pulse` to echo serial input and drive a timer in machine mode. See the [interrupt guide](docs/releases/v0.6.0.md) for addresses and trap behavior. `mise run interrupts` checks UART, software and timer events in both Clang and Kestrel builds.

## Compressed code

Use explicit RV32C mnemonics such as `c.li a0,5` and `c.jr ra` alongside ordinary instructions. The [compact firmware guide](docs/releases/v0.7.0.md) builds a smaller version of the C demo. Run `mise run compressed` to check encodings and compare mixed-width firmware with LLVM.

## Debugging

After `mise run hello`, run `mise run run -- debug build/hello.elf examples/hello/check.dbg` to follow the C call into assembly and verify its result. See the [walkthrough](docs/releases/v0.8.0.md) and [command reference](docs/debug.md). Run `mise run debug` for trace comparisons against LLVM in four firmware builds.

## Flash and RAM

Run `mise run alerts` for a cold boot of a small C sensor program. Read the [board guide](docs/releases/v0.9.0.md) to link firmware with separate storage and runtime addresses and check startup initialization and stack use. Run `mise run board` for LLD comparisons.

## Programmer images

Use `image-map`, `convert`, `compare` and `run-image` on static RV32 ELF, Intel HEX or Motorola S-record firmware. The [image guide](docs/releases/v0.10.0.md) covers physical addresses, entry records and gap fill. Run `mise run images` with LLVM and GNU objcopy for exchange tests.

## Timed I/O

Run `mise run beacon` for a GPIO and PWM demo that produces `build/beacon.vcd`. The [walkthrough](docs/releases/v0.11.0.md) explains the waveform. See [GPIO registers and bench syntax](docs/io.md) to drive your own firmware, or `mise run waves` for a timing comparison.

## Expressions and local labels

See the [dispatch table example](examples/dispatch.s) and [assembler expression guide](docs/releases/v0.12.0.md) for numeric labels, named constants, arithmetic, origin padding and label differences. Run `mise run expressions` to compare against LLVM.

## Static libraries

The [library guide](docs/releases/v0.13.0.md) covers GNU and BSD archive reading, deterministic archive creation and symbol-driven extraction. Run `mise run archives` with LLVM installed or `mise run run -- link-trace --help` for usage.

## Section collection

Use `--gc-sections` before linker input paths to discard unreachable functions and data. See the [placement and retention guide](docs/releases/v0.14.0.md) before enabling it for interrupt tables. Run `mise run collect` for LLD comparisons.

## Macros

Run `mise run run -- expand examples/banner.s` to inspect macro output. The [macro guide](docs/releases/v0.15.0.md) covers parameters, iteration and conditional assembly. Run `mise run macros` for Clang interchange checks.

## C source debugging

Follow the [Clang walkthrough](docs/releases/v0.16.0.md) to list source locations with `lines` and step through C code. Run `mise run lines` for LLVM line-table comparisons.

Use `obj INPUT.s OUTPUT.o --debug-lines` and pass `--debug-lines` before inputs on `link` or `flash` for [mixed assembly and C debugging](docs/releases/v0.17.0.md). Run `mise run link-lines` to compare with LLD.

## Shared-memory simulation

Run `mise run tickets` to compile the [four-hart C example](examples/tickets/worker.c). Try `mise run run -- cluster build/tickets/firmware.elf 4 10000 4 311` to vary the schedule. The [atomic operations guide](docs/releases/v0.19.0.md) covers RV32A, Zabha and Zacas, including the limits of the simulator’s memory model. Run `mise run atomics` for LLVM comparisons.

`cluster INPUT.elf HARTS [LIMIT [QUANTUM [SEED]]]` accepts 1 through 8 harts. They share executable memory, RAM, UART, pins, PWM and time. Registers, software interrupts, timer comparators and cycle counters are private. Firmware must allocate its own per-hart stacks. EBREAK halts only the issuing hart. Exit status 0 means every hart halted, independent of the reported a0 values. Exceeding the global tick limit returns 3. Other simulation errors return 2 and identify the failing hart. The maximum limit is 1,000,000 ticks. The maximum quantum is 10,000 ticks. A zero seed selects fixed round-robin scheduling.

## Linker alignment

The linker resolves R_RISCV_ALIGN in executable sections. It checks NOP padding, trims excess bytes and adjusts symbol sizes, relocation sites and source addresses. The section must be aligned at least as strictly as its internal pads. Other relaxation hints leave instruction sequences intact. Use `-mno-relax` when you control the input toolchain. Run `mise run alignment` to compare both RV32IM and RV32IMC objects with LLD under `--no-relax`.
