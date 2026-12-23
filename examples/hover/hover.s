.rodata
wings_up:
    .half 0b1100000000000011
    .half 0b1111000000001111
    .half 0b0111100110011110
    .half 0b0011111111111100
    .half 0b0000111111110000
    .half 0b0000001111000000
    .half 0b0000001111000000
    .half 0b0000011001100000
wings_level:
    .half 0b0000000000000000
    .half 0b0000000110000000
    .half 0b0111001111001110
    .half 0b1111111111111111
    .half 0b0001111111111000
    .half 0b0000001111000000
    .half 0b0000001111000000
    .half 0b0000011001100000
wings_down:
    .half 0b0000000000000000
    .half 0b0000000110000000
    .half 0b0000001111000000
    .half 0b0001111111111000
    .half 0b0111111111111110
    .half 0b1110001111000111
    .half 0b1000001111000001
    .half 0b0000011001100000
diving:
    .half 0b0110000000000110
    .half 0b0011000000001100
    .half 0b0001100110011000
    .half 0b0001111111111000
    .half 0b0000111111110000
    .half 0b0000011111100000
    .half 0b0000001111000000
    .half 0b0000000110000000
hover_text:
    .asciz "hovering\n"
dive_text:
    .asciz "diving\n"

.equ UART, 0x10000000
.equ PINS, 0x10010000
.equ CLOCK, 0x0200bff8
.equ ALARM, 0x02004000
.equ BUTTON, 1<<24
.equ TICKS_PER_ROW, 32
.equ TIMES_PER_PICTURE, 12

.text
.global _start
_start:
    li s0, PINS
    li s1, UART
    li s2, CLOCK
    li s3, ALARM
    li s4, -1
    li t0, 0x00ffffff
    sw t0, 4(s0)
    sw zero, 4(s3)
    li t0, 128
    csrw mie, t0
beat:
    la a0, wings_up
    call show
    la a0, wings_level
    call show
    la a0, wings_down
    call show
    la a0, wings_level
    call show
    j beat

show:
    lw t0, 0(s0)
    li t1, BUTTON
    and t0, t0, t1
    beq t0, s4, choose
    mv s4, t0
    la t1, hover_text
    beqz t0, print
    la t1, dive_text
print:
    lbu t2, 0(t1)
    beqz t2, choose
    sb t2, 0(s1)
    addi t1, t1, 1
    j print
choose:
    beqz s4, draw
    la a0, diving
draw:
    li t0, TIMES_PER_PICTURE
picture:
    mv t1, a0
    li t2, 1<<16
row:
    lhu t3, 0(t1)
    or t3, t3, t2
    sw t3, 8(s0)
    lw t3, 0(s2)
    addi t3, t3, TICKS_PER_ROW
    sw t3, 0(s3)
    wfi
    addi t1, t1, 2
    slli t2, t2, 1
    srli t3, t2, 24
    beqz t3, row
    addi t0, t0, -1
    bnez t0, picture
    ret
