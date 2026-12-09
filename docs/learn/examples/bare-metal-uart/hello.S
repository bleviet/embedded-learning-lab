// Bare-metal "hello" for the QEMU virt board: write bytes to the PL011 UART.
        .global _start
_start:
        ldr     x1, =0x09000000         // x1 = address of the UART data register (UARTDR)
        adr     x2, msg                 // x2 = address of the first character
1:      ldrb    w3, [x2], #1            // load one byte from memory, then x2 = x2 + 1
        cbz     w3, 2f                  // byte == 0 ? -> end of string, jump to 2
        strb    w3, [x1]                // STORE the byte to the UART register -> it appears on the terminal
        b       1b                      // repeat
2:      wfi                             // wait for interrupt (sleep)
        b       2b
msg:    .asciz  "Hello from a CPU store instruction!\n"
