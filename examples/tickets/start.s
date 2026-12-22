.global _start
.type _start,@function
_start:
    csrr a0,mhartid
    la sp,stacks
    addi t0,a0,1
    slli t0,t0,10
    add sp,sp,t0
    call worker
    ebreak
.size _start,.-_start

.bss
.balign 16
stacks:
    .zero 4096
