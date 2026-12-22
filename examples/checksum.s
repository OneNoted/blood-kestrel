.text
.globl _start
_start:
    la a0, message
    call checksum
    la t0, answer
    sw a0, 0(t0)
    ebreak

checksum:
    mv t1, a0
    li a0, 0x811c9dc5
    li t2, 0x01000193
loop:
    lbu t3, 0(t1)
    beqz t3, done
    xor a0, a0, t3
    mul a0, a0, t2
    addi t1, t1, 1
    j loop
done:
    ret

.rodata
message:
    .asciz "Kestrel: rv32im\n"
.data
.balign 4
answer:
    .word 0
pointers:
    .word message, message+2, answer
