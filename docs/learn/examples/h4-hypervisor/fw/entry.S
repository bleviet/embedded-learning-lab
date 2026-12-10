/* Lab H4: the monitor's trap entry and exit, the "world switch".
 *
 * mscratch always holds the address of the running guest's struct vm. On a trap
 * from the guest (ecall, fault, timer) the hardware jumps here in machine mode:
 *   1. save all 31 registers and the pc (mepc) into that struct vm
 *   2. switch to the monitor's own stack and global pointer, call hv_trap(vm)
 *   3. hv_trap returns the struct vm to run next: the same guest or the other one
 *   4. restore that guest's 31 registers and pc, and mret into user mode */
    .section .text
    .align 4
    .global hv_trap_entry
hv_trap_entry:
    csrrw t6, mscratch, t6          /* t6 = &vm, mscratch = the guest's t6 */
    sw x1,   4(t6)
    sw x2,   8(t6)
    sw x3,  12(t6)
    sw x4,  16(t6)
    sw x5,  20(t6)
    sw x6,  24(t6)
    sw x7,  28(t6)
    sw x8,  32(t6)
    sw x9,  36(t6)
    sw x10, 40(t6)
    sw x11, 44(t6)
    sw x12, 48(t6)
    sw x13, 52(t6)
    sw x14, 56(t6)
    sw x15, 60(t6)
    sw x16, 64(t6)
    sw x17, 68(t6)
    sw x18, 72(t6)
    sw x19, 76(t6)
    sw x20, 80(t6)
    sw x21, 84(t6)
    sw x22, 88(t6)
    sw x23, 92(t6)
    sw x24, 96(t6)
    sw x25, 100(t6)
    sw x26, 104(t6)
    sw x27, 108(t6)
    sw x28, 112(t6)
    sw x29, 116(t6)
    sw x30, 120(t6)
    csrr t5, mscratch               /* the guest's t6 (x31) */
    sw t5, 124(t6)
    csrr t5, mepc
    sw t5, 128(t6)
    la sp, hv_stack + 2048          /* the monitor's own stack */
.option push
.option norelax
    la gp, __global_pointer$        /* and its global pointer */
.option pop
    mv a0, t6
    call hv_trap                    /* a0 = the struct vm to run next */

    .global hv_enter
hv_enter:                           /* also the first entry into a guest, from main() */
    mv t6, a0
    csrw mscratch, t6
    lw t5, 128(t6)
    csrw mepc, t5
    li t5, 0x1800                   /* mstatus.MPP = 00: mret goes to user mode */
    csrc mstatus, t5
    lw x1,   4(t6)
    lw x2,   8(t6)
    lw x3,  12(t6)
    lw x4,  16(t6)
    lw x5,  20(t6)
    lw x6,  24(t6)
    lw x7,  28(t6)
    lw x8,  32(t6)
    lw x9,  36(t6)
    lw x10, 40(t6)
    lw x11, 44(t6)
    lw x12, 48(t6)
    lw x13, 52(t6)
    lw x14, 56(t6)
    lw x15, 60(t6)
    lw x16, 64(t6)
    lw x17, 68(t6)
    lw x18, 72(t6)
    lw x19, 76(t6)
    lw x20, 80(t6)
    lw x21, 84(t6)
    lw x22, 88(t6)
    lw x23, 92(t6)
    lw x24, 96(t6)
    lw x25, 100(t6)
    lw x26, 104(t6)
    lw x27, 108(t6)
    lw x28, 112(t6)
    lw x29, 116(t6)
    lw x30, 120(t6)
    lw x31, 124(t6)                 /* last: t6 itself */
    mret
