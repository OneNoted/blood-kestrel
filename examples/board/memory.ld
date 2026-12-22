ENTRY(_start)
MEMORY {
    flash (rx) : ORIGIN = 0x08000000, LENGTH = 256K
    ram (rw) : ORIGIN = 0x20000000, LENGTH = 64K
}
SECTIONS {
    .text : { *(.text .text.*) } > flash
    .rodata : { *(.rodata .rodata.* .srodata .srodata.*) } > flash
    .data : {
        __data_start = .;
        *(.data .data.* .sdata .sdata.*)
        __data_end = .;
    } > ram AT> flash
    __data_load = LOADADDR(.data);
    __flash_end = LOADADDR(.data) + SIZEOF(.data);
    .bss (NOLOAD) : {
        __bss_start = .;
        *(.bss .bss.* .sbss .sbss.*)
        __bss_end = .;
    } > ram
    __heap_start = ALIGN(16);
    __stack_top = ORIGIN(ram) + LENGTH(ram);
    __stack_limit = __stack_top - 4096;
    __heap_end = __stack_limit;
}
