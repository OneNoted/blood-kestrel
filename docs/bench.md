# Bench plans, waveforms and coverage

A bench plan plays the outside world: it presses buttons and sends bytes at exact ticks and checks what the firmware does. `kestrel bench` exits with 0 if everything was as planned and with 2 and the line of the plan if not, which makes it a test you can run in CI.

```sh
kestrel bench examples/beacon/beacon.s examples/beacon/button.bench --vcd build/beacon.vcd
```

[beacon.s](../examples/beacon/beacon.s) dims a lamp on pin 8 while the button on pin 0 is up. The light is PWM with a period of 20 ticks, 5 high at first and 15 while the button is down. In the waveform the press is at tick 100, and the wider pulse begins at tick 117, when the running period is over.

## The plan

One operation per line, in the order of ticks.

| Operation | Meaning |
| --- | --- |
| `limit 280` | Run at most this many ticks, up to 1,000,000. Required |
| `stop limit` | How the run has to end, `limit` or `ebreak`. Required |
| `period 10` | Nanoseconds per tick in the waveform, 1 if left out |
| `uart "ok\n"` | The whole serial output at the end |
| `drive 50,3,2` | At tick 50 apply levels to pins 0 and 1: the first number is the mask, the second the levels |
| `check 50,3,2` | Expect these levels under the mask |
| `send 60,"?"` | Bytes that arrive on the serial port |
| `seen 80,"!"` | The serial output up to here |

At a tick the operations come first, then the waveform is sampled, then the next instruction runs. An event that is never reached because the program ended is an error.

## Waveforms

`--vcd` writes a Value Change Dump for a viewer such as GTKWave. It has the pins, the levels from outside, direction, pending edges, the PWM level, pending interrupts, whether the processor sleeps, `pc`, the last serial byte and how many there were. Each tick is one sample. The text is limited to 16 MiB.

## Coverage

```sh
kestrel bench examples/hover/hover.s examples/hover/dive.bench --lcov build/hover.info --misses
```

`--lcov` writes the lines and branches that ran for tools that read LCOV, such as `genhtml`. Several plans can follow the program, each gets a fresh machine and the counts add up. `--misses` lists what never ran.

Coverage is measured on machine code with source lines: a line counts as often as its busiest instruction, and a branch has two edges, taken and not. What the compiler removed or merged is not there to be covered. `ecall`, `ebreak` and code without a line are left out. Link objects and C with `-g`, assembly files get their lines by themselves.

## A larger example

`mise run gallery` builds a motor controller in C and assembly for a board with flash and RAM, debugs it, and runs [two plans](../examples/gallery/README.md) that together cover every line and every branch edge.
