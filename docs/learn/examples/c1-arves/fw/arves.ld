/* Memory map of the arves SoC (Harvard: two separate address spaces, both start at 0).
 * Instruction ROM: code only.  Data RAM: variables and stack.
 * To keep the two apart in one linker script, data is linked at 0x8000 in RAM. */
ENTRY(_start)
MEMORY
{
    ROM (rx) : ORIGIN = 0x0000, LENGTH = 0x8000
    RAM (rw) : ORIGIN = 0x8000, LENGTH = 0x8000
}
SECTIONS
{
    .text : { *(.text.start) *(.text*) } > ROM
    .rodata : { *(.rodata*) *(.srodata*) } > ROM
    .data : { *(.data*) *(.sdata*) } > RAM
    .bss (NOLOAD) : { *(.bss*) *(.sbss*) *(COMMON) } > RAM
    /DISCARD/ : { *(.note*) }   /* e.g. a build-id note: it would land at address 0 */
}
/* The core starts executing at address 0 after reset. */
ASSERT(_start == 0, "_start must be at the reset address 0")
/* The core's loads only reach RAM, and nothing copies data from ROM to RAM. */
ASSERT(SIZEOF(.rodata) == 0, "constants in ROM: the core cannot load them")
ASSERT(SIZEOF(.data) == 0, "initialised data: nothing copies it into RAM")
