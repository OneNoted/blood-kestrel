.equ UART,0x10000000
.equ DIAGNOSTICS,1

.macro put value:req, count=1
    .ifeq \count
        .exitm
    .endif
    li t0,\value
    li t1,\count
.Lwrite\@:
    sb t0,0(s0)
    addi t1,t1,-1
    bnez t1,.Lwrite\@
.endm

.macro progress n:req
    .set STEP,1
    .rept \n
        put (48+STEP)
        .set STEP,STEP+1
    .endr
.endm

.text
.global _start
_start:
    li s0,UART
    .irp ch,66,79,79,84,32
        put \ch
    .endr
    .if DIAGNOSTICS
        progress 3
        put count=3,value=46
    .else
        put 45
    .endif
    put 63,0
    .irpc digit,42
        put (48+\digit)
    .endr
    put 10
    li a0,0
    ebreak
.purgem put
