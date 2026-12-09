# Reset code for the arves SoC: set up a stack in RAM, call main, then stop.
        .section .text.start
        .global _start
_start:
        li      sp, 0xF000          # stack grows down from 0xF000 in the data RAM
        call    main                # result comes back in a0 (x10)
done:   j       done                # "j ." = 0x0000006f: the testbench stops here
