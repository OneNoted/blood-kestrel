addi t0, zero, 0
beq a2, zero, 36
lw t1, 0(a0)
lw t2, 0(a1)
mul t3, t1, t2
add t0, t0, t3
addi a0, a0, 4
addi a1, a1, 4
addi a2, a2, -1
bne a2, zero, -28
addi a0, t0, 0
jalr zero, 0(ra)
