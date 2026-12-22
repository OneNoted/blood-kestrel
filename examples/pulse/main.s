.text
.global _start
_start:
    li s0, 0x10000000
    li s1, 0x02000000
    li s2, 0x02004000
    li s3, 0x0200bff8
    li s4, 4
    la t0, vectors
    ori t0, t0, 1
    csrw mtvec, t0
    li t0, 0x888
    csrw mie, t0
    li t0, 1
    sb t0, 1(s0)
    sw t0, 0(s1)
    li t0, 100
    sw t0, 0(s2)
    sw zero, 4(s2)
    csrsi mstatus, 8
idle:
    wfi
    bnez s4, idle
    li t0, 10
    sb t0, 0(s0)
    li a0, 0
    ebreak

.balign 64
vectors:
    j unexpected
    j unexpected
    j unexpected
    j software
    j unexpected
    j unexpected
    j unexpected
    j timer
    j unexpected
    j unexpected
    j unexpected
    j serial

software:
    sw zero, 0(s1)
    li t0, 58
    sb t0, 0(s0)
    mret

timer:
    lw t0, 0(s3)
    addi t0, t0, 64
    sw t0, 0(s2)
    li t0, 46
    sb t0, 0(s0)
    addi s4, s4, -1
    mret

serial:
    lbu t0, 0(s0)
    sb t0, 0(s0)
    mret

unexpected:
    csrr a0, mcause
    ebreak
