# Changelog

## 0.20.0

Kestrel now builds with Blood itself.

- A page where the assembler and the chip run in the browser, with registers, memory, pins, serial port and a time slider.
- `run`, `debug`, `bench` and `link` take assembly files directly.
- Sixteen commands with options and `--help` replace 33 with fixed positions. `obj` is now `asm`, `asm` is `link --flat`, `map`, `link-map`, `link-trace` and `flash-map` are `link --map`, `flash` is `link --board`, `reset`, `run-image` and `cluster` are `run` with options, `debug-reset` is `debug --board`, `bench-reset`, `cover` and `cover-reset` are `bench` with options, `image-map` is `image`, `ar-list` and `ar-get` are `ar list` and `ar extract`.
- The debugger reads from the terminal when there is no script, and `help` lists its commands.
- Link problems in assembly name the source line.
- `dis` lists the code of ELF files with their labels.
- A dot as the target of a jump is the address of the jump, so `j .` waits forever.
- Results can be written through links and to devices such as `/dev/stdout`.
- A WebAssembly library with `assemble`, `advance` and `peek`.
- The guides are sorted by topic. The Python proof scripts are gone except the comparison with LLVM, LLD and objcopy.

## Earlier versions

- 0.19.0: atomic instructions and several harts on shared memory
- 0.18.0: pins in the debugger, line and branch coverage, LCOV
- 0.17.0: source lines for assembly and C in one executable
- 0.16.0: C source lines in the debugger
- 0.15.0: macros, repeats and conditional assembly
- 0.14.0: unused sections can be left out
- 0.13.0: static libraries
- 0.12.0: expressions and local labels
- 0.11.0: pins, PWM, bench plans and waveforms
- 0.10.0: Intel HEX and S-records
- 0.9.0: boards with flash and RAM, stack measurement
- 0.8.0: scriptable debugger
- 0.7.0: compressed instructions
- 0.6.0: serial input, timer and interrupts
- 0.5.0: simulator
- 0.4.0: linker
- 0.3.0: ELF objects
- 0.2.0: labels, sections and data
- 0.1.0: assembler and disassembler for RV32IM
