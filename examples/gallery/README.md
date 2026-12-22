# Kinetic sculpture demo

From the repository root, run `mise run gallery` with Clang on PATH. The task builds [panel.c](panel.c) for RV32IMC with machine CSRs. Kestrel assembles the shared [startup](../board/boot.s) and [interrupt setup](listen.s), links the controller for the [Sparrow board](../board/sparrow.board) and produces ELF and Intel HEX in build/gallery. No physical board is required.

The virtual panel has four buttons. Each rising edge triggers the same machine interrupt. When several events arrive together the controller checks them in this order.

| Input | Meaning | Serial response |
| --- | --- | --- |
| 8 | Toggle panel lock | L when locked, a dot when released |
| 4 | Stop | A dot |
| 1 | Start or resume forward motion | > |
| 2 | Change direction | < or > when moving, ? while idle |

Other inputs while locked produce !. The idle controller prints a dot on startup. Output pin 10 enables motion and pin 8 selects reverse. Pin 9 drives a lamp at 24 of 64 ticks during motion. It stays lit while locked and dark while idle.

## Replay a button sequence

```sh
mise run run -- bench-reset examples/board/sparrow.board build/gallery/gallery.elf examples/gallery/spin.bench build/gallery/replay.vcd
```

Open the VCD in a waveform viewer. Compare external, pending, mip, waiting and pc near tick 300 at 3000 ns. The button press latches a pending bit and wakes the sleeping CPU. The PC enters change, the handler clears the event and writes output levels. A staged change in brightness takes effect at a PWM period boundary. The serial transcript should be `.><>.`. The [second plan](lock.bench) presses start and lock together to check priority.

## Replay the debugger session

```sh
mise run run -- debug-reset examples/board/sparrow.board build/gallery/gallery.elf examples/gallery/demo.dbg
```

The [script](demo.dbg) verifies the copied brightness and cleared mode, then pauses in the C handler on line 42. The backtrace shows the interrupted assembly frame. The script asserts the active lamp duty and reverses the motor. Its final report lists the control paths missed by this single run. Compare that with the merged LCOV tracefile in build/gallery/gallery.info from the two bench plans. Compiler versions and optimization choices can change the source ranges and edge totals.

For an independent check, run `mise run coverage` with LLD, llvm-objdump and llvm-dwarfdump installed.
