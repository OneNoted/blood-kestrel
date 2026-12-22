# GPIO and PWM reference

The simulated device exposes 32 pins. All registers require aligned 32-bit access. Bit zero refers to pin zero. External drivers provide a 32-bit value, initially zero. For each pin the direction register selects either the external level or the output driver. Output drivers override external levels without an electrical contention model.

## GPIO at 0x10010000

| Decimal offset | Access | Register |
| --- | --- | --- |
| 0 | R | Resolved pin levels |
| 4 | RW | Direction, one selects output |
| 8 | RW | Software output latch |
| 12 | W | Set selected latch bits |
| 16 | W | Clear selected latch bits |
| 20 | W | Toggle selected latch bits |
| 24 | RW | Capture rising edges |
| 28 | RW | Capture falling edges |
| 32 | RW | Latched events, write ones to clear |
| 36 | RW | Interrupt enable mask |
| 40 | R | Raw external levels |

Capture follows resolved pins, including output changes and direction switches. Multiple events on one pin collapse into one pending bit until acknowledged. A pending bit with its interrupt enabled raises machine external interrupt 11. The UART shares this line. Software must acknowledge GPIO and drain any enabled UART queue before expecting the line to drop.

## PWM at 0x10010040

| Decimal offset | Access | Register |
| --- | --- | --- |
| 0 | RW | Bit zero enables PWM |
| 4 | RW | Staged period in ticks, minimum one |
| 8 | RW | Staged high duration in ticks |
| 12 | RW | Staged mask of pins driven by PWM |
| 16 | R | Current phase |
| 20 | R | Active period |
| 24 | R | Active high duration |
| 28 | R | Active pin mask |

Staged and active periods start at one. Other registers start at zero. Enabling starts phase zero at the end of the enabling instruction. The phase advances on completed machine ticks including trap entry and idle ticks. At wrap, staged period, duty and mask become active together. PWM drives high when phase is strictly below duty. Duty zero is continuously low. A duty at least as large as the period is continuously high. Disabled PWM immediately returns output control to the software latch. GPIO direction must still select output.

## Bench files

Run `bench INPUT.elf PLAN [OUTPUT.vcd]` or `bench-reset BOARD INPUT.elf PLAN [OUTPUT.vcd]`. A plan uses comma-separated arguments, one operation per line. A hash starts a comment outside a quoted string.

| Operation | Meaning |
| --- | --- |
| `limit 280` | Required maximum completed ticks, 1 through 1,000,000 |
| `stop limit` | Required stop mode, either limit or ebreak |
| `period 10` | VCD time per tick in ns, default one |
| `uart "ok\\n"` | Expected full serial output at completion |
| `drive 50,3,2` | At tick 50, drive pins 1 and 0 high and low respectively |
| `check 50,3,2` | Expect the resolved levels under the mask |
| `send 60,"?"` | Append bytes to the serial receive queue |
| `seen 80,"!"` | Expect this exact output through tick 80 |

Use nondecreasing ticks. At each boundary Kestrel applies events in file order, samples signals, then either stops at the limit or attempts another cycle. The last boundary may include events. An earlier EBREAK fails the bench if an event remains. VCD stores the final state at each tick, so several changes to a pin within one boundary can set pending bits without appearing as separate transitions. The 16 MiB trace limit applies to text output.

A signal called uart_tx carries the last transmitted byte. Watch uart_count to identify repeated equal bytes. Timing represents simulator steps and does not model UART baud rate, instruction pipeline timing or analog pin transitions.
