# The debugger

```sh
kestrel debug examples/checksum.s
```

Type commands, or put them in a file and pass it after the program. `help` lists them, end of input leaves.

```text
break checksum
break at 0x80000020 <checksum>
continue
breakpoint at 0x80000020 <checksum> retired=4 ticks=4
finish
finish at 0x80000010 retired=108 ticks=108
regs a0
a0=0xedebea4a
```

A script is also a test. `expect` compares a register, memory, the serial output or the reason of a stop, and the first difference ends the run with status 2 and the line of the script. The output is written once, when the script has passed. [check.dbg](../examples/hello/check.dbg) follows a call from C into assembly this way.

`--serial FILE` gives bytes to the serial port and `--board FILE` starts cold from flash. Write one command per line, with commas between the arguments. A `#` starts a comment.

An address can be decimal, hex, binary, an ELF symbol, `.` for the current PC or a register preceded by a percent sign. Add or subtract one unsigned byte offset, as in `buffer+12`, `%sp-16` or `.+4`. Exported symbols take precedence over locals. Repeated local names require numeric addresses. Breakpoints and watches evaluate the expression once, when installed.

## Inspection

| Command | Result |
| --- | --- |
| `where` | PC, nearest containing symbol if available, retired count and timer |
| `regs` | PC and all 32 integer registers |
| `regs ra,a0,pc,csr.mepc` | Selected registers or CSRs by name or number |
| `dis .,5` | Five instructions starting at the PC |
| `bytes buffer,8` | Eight readable bytes |
| `words %sp,2` | Two naturally aligned little-endian 32-bit words |
| `bt` | Current PC and runtime call and trap frames |
| `trace 32` | Most recent 32 completed ticks including idle and trap entries |

Memory and disassembly counts default to one and accept up to 256 items. Inspection respects segment permissions and excludes MMIO. Trace defaults to 16 ticks and retains up to 256. A fault that stops execution without advancing the machine has no trace entry.

## Execution

| Command | Behavior |
| --- | --- |
| `break main` | Stop before executing at main |
| `clear main` | Remove the breakpoint at main |
| `clear` | Remove all breakpoints |
| `continue` | Resume until a stop or the tick limit |
| `step 3` | Advance at most three ticks |
| `until done,500` | Run to an address with an explicit tick budget |
| `next` | Advance one tick, stepping over a call or trap |
| `finish` | Stop after the innermost observed frame returns |
| `watch rw,buffer,8` | Stop after a data transfer overlapping any byte in the range |
| `unwatch` | Remove all watches |
| `send "ok\n"` | Append three UART input bytes |

Step defaults to one tick. Continue, until, next and finish default to 100,000 ticks. All accept a final tick count from 1 through 1,000,000. One tick may retire an instruction, enter a handler or wait. Breakpoints remain active during stepping. Resuming a breakpoint ignores it once so the instruction can run. A watch stops after the bus operation and before any breakpoint on the following instruction. Modes `r`, `w` and `rw` include MMIO. Reads into x0 still count. Instruction fetches and failed transfers never trigger watches.

A JAL or JALR writing x1 or x5 opens a frame. A JALR writing x0 to the recorded successor closes the call, including equivalent compressed forms. Trap entry opens a separate frame closed by MRET. This follows execution from reset. Nonlocal jumps, hand-written returns and unusual link conventions can confuse the stack. Beyond 256 nested frames, backtraces and step-over become unavailable. Ordinary stepping and breakpoints remain usable.

## Checks and measurements

```text
profile on
until main
expect stop,target
expect pc,main
watch w,0x10000000,1
continue
expect stop,watch
expect uart,"S"
profile off
profile 8
```

Check a register with `expect a0,204`, `expect csr.mcause,11` or `expect sp,stack_top`. Compare memory with `expect word,item,204`, `expect half,item,204` or `expect byte,item,204`. Use `expect uart,"A\0\xff"` for the exact serial output since boot. Negative literals represent 32-bit two’s complement values. Scripts collect up to 4 MiB of log output. The CLI writes the log once on success.

Stop names include `entry`, `breakpoint`, `target`, `step`, `next`, `finish`, `watch`, `limit`, `fault`, `overflow` and `ebreak`. The last one means that the firmware executed EBREAK. A configured exception handler can absorb faults and continue.

Profiling starts disabled. Toggle with `profile on` and `profile off`. The command `profile reset` clears counters and preserves the toggle. Use `profile` for ten hottest PCs or give a count from 1 through 100. Ties use lower PC first. The first 65,536 distinct retired addresses receive individual counts. Further sites contribute to totals and increment `untracked` on each retirement. Writes to machine counters do not affect debugger counts.

## Stack budgets

Start measurement after runtime code initializes sp. The board example uses `until main` followed by `stack on`, which reads `__stack_limit` and `__stack_top` from the ELF. For other firmware use `stack on,LOW,TOP` with explicit addresses. Both endpoints are legal pointer values for a downward-growing stack. Restarting measurement clears old results.

`stack` shows peak depth, total reserved bytes and the number of completed writes overlapping the range. `stack off` prints and stops measurement. `stack check,512` fails if the pointer left the region at any time or the observed depth exceeded 512 bytes. This check samples the register after every completed tick, including interrupts. It cannot catch writes through other pointers outside the reserved area or prove a worst case across unexecuted paths.

## Source lines

Use `source [ADDRESS]` for a file, line and column or `??` for unmapped code. The default address is the current PC. Use `break-line PATH,LINE` to set a regular breakpoint at the first statement for that line. A path suffix such as `main.c` works if unambiguous. Clear it by address. Use `step-line [TICKS]` to enter the next mapped file or line, skipping column changes. It defaults to 100,000 ticks and honors other stops. Verify a successful step with `expect stop,step-line`. Invalid or missing metadata disables these commands while leaving instruction debugging available.

After `mise run hello`, this stops in `main.c` and then in `start.s`:

```sh
kestrel lines build/hello.elf
kestrel debug build/hello.elf examples/hello/mixed.dbg
```

Line tables of DWARF 2 to 5 are read. Local variables and inlined calls are not.

## Pin controls and branch coverage

`drive MASK,VALUE` updates external pins without advancing time. `expect pins,MASK,VALUE` checks the resolved levels. `until-pins MASK,VALUE[,TICKS]` stops as soon as the levels match, including at the current tick. The default budget is 100,000 ticks. Use `expect stop,pins` for a successful match.

Use the following read-only names with `regs` and `expect`.

- GPIO supports `gpio.pins`, `gpio.direction`, `gpio.output`, `gpio.rising`, `gpio.falling`, `gpio.pending`, `gpio.enable` and `gpio.external`.
- PWM supports `pwm.enable`, `pwm.phase`, the staged values `pwm.period`, `pwm.duty`, `pwm.mask` and active values `pwm.live_period`, `pwm.live_duty`, `pwm.live_mask`.

Enable `profile on` to count retired instructions. Run `branches` for observed branch outcomes, `coverage` for per-file totals or `coverage misses` to list missing lines and edge directions. [Bench plans](bench.md) write the same as LCOV.

## Atomics

`reservation` shows the current reserved address. `reservation none` asserts that no reservation is held, and `reservation ADDRESS` checks the actual word address. Debugger stops leave a reservation intact. AMO watchpoints match either read or write mode and show the old and new values in a single event. Profiles count both accesses. Failed compare-exchange records a read, while an unsuccessful SC records no transfer.
