.section .text.unused,"ax",@progbits
unused:
    la a0,unused_buffer
    ret

.section .text.start,"ax",@progbits
.global _start
_start:
    la t0,message
    li t1,0x10000000
1:
    lbu t2,0(t0)
    beqz t2,2f
    sb t2,0(t1)
    addi t0,t0,1
    j 1b
2:
    li a0,0
    ebreak

.pushsection .rodata.msg,"a",@progbits
message:
    .asciz "active\n"
.popsection

.section .text.monitor,"ax",@progbits
.global monitor
monitor:
    li a0,7
    ret

.section .rodata.vectors,"aR",@progbits
    .word interrupt

.section .text.irq,"ax",@progbits
interrupt:
    mret

.section .bss.unused,"aw",@nobits
unused_buffer:
    .zero 1024
