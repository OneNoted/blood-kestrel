.text
.global _start
.type _start, @function
_start:
    la sp,__stack_top
    la t0,__data_load
    la t1,__data_start
    la t2,__data_end
    j copied
copy:
    lbu t3,0(t0)
    sb t3,0(t1)
    addi t0,t0,1
    addi t1,t1,1
copied:
    bltu t1,t2,copy
    la t1,__bss_start
    la t2,__bss_end
    j cleared
clear:
    sb zero,0(t1)
    addi t1,t1,1
cleared:
    bltu t1,t2,clear
    call main
    ebreak
.size _start, .-_start
