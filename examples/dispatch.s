.equ UART,1<<28
.equiv ENTRY_BYTES,2
.equ N,4

.global _start
.text
_start:
    lui t0,%hi(UART)
    la s0,offsets
    la s1,handlers
    li s2,N
1:
    lh t1,0(s0)
    add t1,t1,s1
    jalr ra,0(t1)
    sb a0,%lo(UART)(t0)
    addi s0,s0,ENTRY_BYTES
    addi s2,s2,-1
    bnez s2,1b
    j 1f
handlers:
letter_o:
    li a0,79
    ret
letter_k:
    li a0,75
    ret
line_feed:
    li a0,10
    ret
bang:
    li a0,33
    ret
1:
    li a0,0
    ebreak

.rodata
offsets:
    .half letter_o-handlers,letter_k-handlers
    .half bang-handlers,line_feed-handlers
    .org 16,0xff
    .fill N,ENTRY_BYTES,0xabcd
