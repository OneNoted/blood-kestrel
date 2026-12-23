# The assembler

Kestrel reads GNU style RISC-V assembly, one statement per line, with operands separated by commas. A `#` starts a comment. The same assembler runs in [the browser](https://onenoted.github.io/blood-kestrel/).

```sh
kestrel run examples/banner.s
kestrel asm examples/banner.s -o build/banner.o
kestrel expand examples/banner.s
kestrel encode 'lw a0, 4(sp)'
kestrel decode 0xfff00513
```

`run` assembles, links and runs in one step. `asm` writes an ELF object that LLD can link too, with source lines if you pass `-g`. `expand` prints the source after macros and conditions. Error messages name the line, and for macros the lines of the calls that led there.

## Instructions

| Set | Contents |
| --- | --- |
| RV32I | Everything, with `fence` and `fence.i` |
| M | Multiplication and division |
| A, Zabha, Zacas | `lr.w`, `sc.w`, `amo*.w`, the byte and halfword forms, `amocas` up to `amocas.d` on even register pairs |
| C | The integer forms, written with their `c.` names |
| Zicsr | `csrrw` and its relatives, with CSRs by name or number |

Registers go by `x0` to `x31` or by their ABI names, `fp` included. Kestrel never picks a compact instruction for you and never changes the width of one to make a jump fit. The first `c.` mnemonic, or `.option rvc`, switches the file to halfword alignment.

These shorthands are known:

- `li` loads any 32-bit value with one or two instructions. `la`, `lla`, `call` and `tail` always take two.
- `nop`, `mv`, `not`, `neg`, `seqz`, `snez`, `sltz`, `sgtz`
- `j`, `jr`, `ret`, `jal` and `jalr` with one operand
- `beqz`, `bnez`, `bltz`, `bgez`, `blez`, `bgtz`, `bgt`, `ble`, `bgtu`, `bleu`
- `csrr`, `csrw`, `csrs`, `csrc`, `csrwi`, `csrsi`, `csrci`, `rdcycle`, `rdtime`, `rdinstret` and their high halves

## Labels and expressions

A label is a name and a colon. The labels `0:` to `9:` can be used again and again: `1b` is the nearest `1:` before, `1f` the next one after. In a branch or jump a bare number is a distance in bytes.

Numbers are decimal, `0x` or `0b`. Operators bind like in the GNU assembler: `* / % << >>` first, then `& ^ |`, then `+ -`. So `1 + 2 << 3` is 17, and parentheses are clearer. Every intermediate value has to fit 32 bits, signed or unsigned.

`.` is the current address, in a jump such as `j .` and in a distance such as `. - start`. Two labels of the same section can be subtracted, which gives tables that do not care where they are loaded, as in [dispatch.s](../examples/dispatch.s). `%hi` and `%lo` split an address, `%pcrel_hi` and `%pcrel_lo` split a distance.

`.equ` and `.equiv` name a constant for good, `.set` can change it later. Define constants before you use them.

## Data and sections

| Directive | Effect |
| --- | --- |
| `.byte`, `.half`, `.word` | Integers of 1, 2 and 4 bytes. `.word` takes addresses such as `message+2` |
| `.ascii`, `.asciz`, `.string` | UTF-8 text with escapes. The last two add a zero |
| `.zero`, `.space`, `.fill`, `.org` | Repeat a byte or a pattern, or advance to an offset |
| `.balign`, `.align`, `.p2align` | Align to a number of bytes, or to a power of two |
| `.text`, `.rodata`, `.data`, `.bss`, `.section` | Switch sections. `.pushsection`, `.popsection` and `.previous` go back |
| `.global`, `.weak`, `.type`, `.size` | Describe symbols for the linker and the debugger |

Named sections have to belong to one of the four families: `.section .text.poll,"ax",@progbits`. The flag `R` keeps a section when unused ones are collected.

## Macros

[banner.s](../examples/banner.s) uses most of this.

```asm
.macro put value:req, count=1
    li t0,\value
    li t1,\count
.Lwrite\@:
    sb t0,0(s0)
    addi t1,t1,-1
    bnez t1,.Lwrite\@
.endm

    put 66
    put count=3,value=46
```

`\@` is a number that differs for each call, `\()` separates a parameter from the text after it. `.exitm` leaves a macro early and `.purgem` forgets it. `.rept` repeats, `.irp` walks through a list, `.irpc` through characters. `.if`, `.ifeq`, `.ifgt`, `.ifdef` and their relatives choose what is assembled, `.error` stops.

## Limits

Macros cannot be defined inside macros. Expansion stops at 32 levels, 65,536 repeats of one block, 200,000 steps or 8 MiB of text. A section holds up to 16 MiB. There is no `.include`, no floating point and no RV64.
