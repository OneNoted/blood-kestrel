.text
.global _start
.type _start, @function
_start:
    li s0,0x10010000
    li s1,0x10000000
    la t0,external
    csrw mtvec,t0
    li t0,2048
    csrw mie,t0
    li t0,256
    sw t0,4(s0)
    sw t0,76(s0)
    li t0,20
    sw t0,68(s0)
    li t0,5
    sw t0,72(s0)
    li t0,1
    sw t0,64(s0)
    sw t0,24(s0)
    sw t0,28(s0)
    sw t0,36(s0)
    sb t0,1(s1)
    csrsi mstatus,8
idle:
    wfi
    j idle
.size _start, .-_start

.type external, @function
external:
    lw t0,32(s0)
    beqz t0,echo
    sw t0,32(s0)
    lw t0,0(s0)
    andi t0,t0,1
    beqz t0,dim
    li t0,15
    li t1,43
    j update
dim:
    li t0,5
    li t1,45
update:
    sw t0,72(s0)
    sb t1,0(s1)
    mret
echo:
    lbu t1,0(s1)
    sb t1,0(s1)
    mret
.size external, .-external
