.text
.global _start
.type _start, @function
_start:
    la sp, stack_top
    call main
    ebreak
.size _start, .-_start

.global putc
.type putc, @function
putc:
    li t0, 0x10000000
    sb a0, 0(t0)
    ret
.size putc, .-putc

.global sum_squares
.type sum_squares, @function
sum_squares:
    mv t0, a0
    li a0, 0
    beqz a1, done
loop:
    lw t1, 0(t0)
    mul t1, t1, t1
    add a0, a0, t1
    addi a1, a1, -1
    addi t0, t0, 4
    bnez a1, loop
done:
    ret
.size sum_squares, .-sum_squares

.bss
.balign 16
stack:
    .zero 4096
stack_top:
