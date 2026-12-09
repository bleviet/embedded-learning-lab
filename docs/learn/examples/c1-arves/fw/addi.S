# The example program from the arves README, plus a final "j ." so the testbench stops.
# Five ADDI instructions: rd = rs1 + immediate.
        .section .text.start
        .global _start
_start:
        addi    x1, x0,  1000       # x1 = 0    + 1000 = 1000
        addi    x2, x1,  2000       # x2 = 1000 + 2000 = 3000
        addi    x3, x2, -1000       # x3 = 3000 - 1000 = 2000
        addi    x4, x3, -2000       # x4 = 2000 - 2000 = 0
        addi    x5, x4,  1000       # x5 = 0    + 1000 = 1000
        addi    x10, x5, 0          # a0 (= x10) = x5: the testbench checks a0
done:   j       done                # "j ." = 0x0000006f: the testbench stops here
