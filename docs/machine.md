# The simulated chip

One tick runs one instruction, enters a trap or idles in `wfi`. The same program and the same inputs give the same run, tick for tick.

## Addresses

| Address | Width | Device |
| --- | --- | --- |
| 0x02000000 | word | Software interrupt, bit 0 |
| 0x02004000 | two words | Alarm: the timer interrupt is pending while the clock is at or past it |
| 0x0200bff8 | two words | Clock, one count per tick |
| 0x10000000 | byte | Serial port: load the next input byte, store an output byte |
| 0x10000001 | byte | Bit 0 enables the receive interrupt |
| 0x10000005 | byte | Bit 0 says that input is waiting, bits 5 and 6 that output is ready |
| 0x10010000 | words | Pins, see below |
| 0x10010040 | words | PWM, see below |
| 0x80000000 | any | Where programs go without a board file |

Devices accept only the widths in the table. To move the alarm safely, store all ones to its low half, then the high half, then the low half. A program that ends stops at `ebreak`.

All registers start at zero, `sp` too. Memory outside the program does not exist: an access there, a misaligned one or a store into code is a fault. If `mtvec` is set the firmware gets it as an exception, otherwise the simulator stops and says what happened.

## Interrupts

`mtvec` works in direct and vectored mode. The external interrupt (11) comes before software (3) and timer (7). It is shared by the serial port and the pins. `wfi` ends when an enabled interrupt is pending, even if `mstatus.MIE` is off. [examples/pulse/main.s](../examples/pulse/main.s) uses all three:

```sh
kestrel run examples/pulse/main.s --ticks 800 --serial examples/pulse/message.bin
```

The CSRs are `mstatus`, `misa`, `mie`, `mip`, `mtvec`, `mscratch`, `mepc`, `mcause`, `mtval`, `mhartid`, the cycle, time and instruction counters with their high halves, and the vendor numbers, which read as zero. There is machine mode only.

## Pins

32 pins. Pin 0 is bit 0. Registers are words.

| Offset | Access | Register |
| --- | --- | --- |
| 0 | R | Levels |
| 4 | RW | Direction, 1 for output |
| 8 | RW | Output |
| 12, 16, 20 | W | Set, clear or toggle output bits |
| 24, 28 | RW | Watch for rising, falling edges |
| 32 | RW | Edges seen, write ones to clear |
| 36 | RW | Which of them interrupt |
| 40 | R | Levels from outside |

An output ignores what is applied from outside. Edges are taken from the resulting level, so your own output and a change of direction count. Several edges on one pin leave one bit.

## PWM

| Offset | Access | Register |
| --- | --- | --- |
| 0 | RW | Bit 0 turns it on |
| 4 | RW | Period in ticks, at least 1 |
| 8 | RW | Ticks high |
| 12 | RW | Pins it drives |
| 16 | R | Position in the period |
| 20, 24, 28 | R | Period, ticks high and pins in use now |

New values take effect together at the end of the running period. The pins also have to be outputs. PWM keeps going while the processor sleeps, as in [beacon.s](../examples/beacon/beacon.s).

## Several harts

```sh
clang --target=riscv32 -march=rv32imac -mabi=ilp32 -mno-relax -ffreestanding -Os \
    -c examples/tickets/worker.c -o build/worker.o
kestrel run --harts 4 examples/tickets/start.s build/worker.o
kestrel run --harts 4 --quantum 4 --seed 311 examples/tickets/start.s build/worker.o
```

`--harts` runs 1 to 8 harts on the same memory and devices. Registers, alarm and software interrupt are private to each. All start at the same place, so the program picks a stack by `mhartid`. `ebreak` stops one hart, and the run ends when all have stopped. `--quantum` is the longest turn a hart gets, and `--seed` shuffles the turns in a way that can be repeated.

A store by another hart into the reserved word, any trap and any `sc.w` end a reservation. The report counts successful and failed `sc.w` for each hart.

## What it does not model

Pipelines, caches, bus delays and the baud rate do not exist, so ticks are not time on a real part. Memory is sequential: instructions take effect one after another in the order of the turns. A lock that works here can still be wrong on hardware with weak ordering.
