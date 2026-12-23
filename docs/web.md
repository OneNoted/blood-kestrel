# Kestrel in a web page

`mise run site` builds [the page](https://onenoted.github.io/blood-kestrel/) into `build/site`. Any static server can show it:

```sh
mise run site
python3 -m http.server --directory build/site
```

The assembler and the chip come as one WebAssembly module, `kestrel.wasm`, which imports nothing. [site/machine.js](../site/machine.js) is a small wrapper that you can copy.

```js
import { load } from "./machine.js";

const kestrel = await load(fetch("kestrel.wasm"));
const program = kestrel.assemble(".global _start\n_start: li a0, 42\nebreak");
const frame = kestrel.advance(program.machine, { ticks: 1000 });
console.log(frame.stop, frame.registers[10]);
```

It prints `Ebreak 42`.

A machine is a `Uint8Array`, usually a few hundred bytes. `advance` does not change it and returns the next one in `frame.machine`. Keep an old one and you can go back to it, or run it twice with different buttons.

| Call | Arguments | Result |
| --- | --- | --- |
| `assemble(source)` | Text with a global `_start` | `entry`, `bytes`, `architecture`, `sections`, `machine`, and `rows` with the address, word, disassembly, label and source line of each instruction |
| `advance(machine, options)` | `ticks`, at most 100,000 per call, `instructions`, `breakpoints` as addresses, `serial` as text, `levels` of the pins | `stop`, `reason`, `ticks`, `pc`, `retired`, `registers`, `serial`, `pins`, `outputs`, `edges`, `touch`, `is_waiting`, `machine` |
| `peek(machine, address, count)` | | The bytes there, fewer if the memory ends |

`stop` is `Ticks`, `Instructions`, `Line`, `Ebreak` or `Fault`. `edges` is a flat list of ticks since the call began and pin levels. `touch` is the last access to memory. `serial` has the bytes sent during this call only.

A program that does not assemble throws a `Refusal` with a `message` and, where one is to blame, a `line`. Programs may use up to 1 MiB of memory.

Without the wrapper: the exports are `kestrel_assemble`, `kestrel_advance` and `kestrel_peek`, every slice is a pointer and a length, and `blood_alloc` and `blood_free` manage them. Answers begin with the length of their JSON as a little-endian word, then the JSON, then the machine. The return value is the size of the whole answer. If it is more than you had room for, nothing was written and you call again with more.
