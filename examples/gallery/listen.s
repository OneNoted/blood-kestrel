.text
.global listen
.type listen,@function
listen:
    la t0,change
    csrw mtvec,t0
    li t0,2048
    csrw mie,t0
    csrsi mstatus,8
sleep:
    wfi
    j sleep
.size listen,.-listen
