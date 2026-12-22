.text
.global _start
.type _start, @function
_start:
    la sp, stack_top
    call main
    c.ebreak
.size _start, .-_start

.global putc
.type putc, @function
putc:
    lui t0,0x10000
    sb a0,0(t0)
    c.jr ra
.size putc, .-putc

.global sum_squares
.type sum_squares, @function
sum_squares:
    c.mv a2,a0
    c.li a0,0
    c.j check
square:
    c.lw a3,0(a2)
    mul a3,a3,a3
    c.add a0,a3
    c.addi a1,-1
    c.addi a2,4
check:
    c.bnez a1,square
    c.jr ra
.size sum_squares, .-sum_squares

.bss
.balign 16
stack:
    .zero 4096
stack_top:
