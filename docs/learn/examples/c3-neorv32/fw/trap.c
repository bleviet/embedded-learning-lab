/* Lab C3, step 2: the popc instruction from lab C2 on a CPU that does not know it.
 * NEORV32 raises an illegal-instruction exception. A trap handler decodes the
 * instruction word from mtval, computes the result in software, writes it into
 * the saved rd and lets the program continue: the instruction is emulated. */
#include "lab.h"

#define N 64

unsigned int data[N];
volatile int traps;
uint32_t first_mcause, first_mepc, first_mtval;  /* CSRs of the first trap */

/* popc rd, rs1: custom-0 opcode, R-type, funct3 = 5, funct7 = 0, rs2 unused (x0) */
static inline int popc(unsigned int x)
{
    int n;
    __asm__ volatile (".insn r CUSTOM_0, 5, 0, %0, %1, x0" : "=r"(n) : "r"(x));
    return n;
}

static int popcount_sw(unsigned int x)
{
    int n = 0;
    while (x) {
        x &= x - 1;
        n++;
    }
    return n;
}

/* called by the NEORV32 runtime environment (RTE) for mcause = 2 */
static void illegal_instruction(void)
{
    uint32_t inst = neorv32_cpu_csr_read(CSR_MTVAL);
    if (traps == 0) {
        first_mcause = neorv32_cpu_csr_read(CSR_MCAUSE);
        first_mepc   = neorv32_cpu_csr_read(CSR_MEPC);
        first_mtval  = inst;
    }

    if ((inst & 0xfe00707fu) != 0x0000500bu) {   /* not popc: give up */
        neorv32_uart0_printf("unknown instruction %x\n", inst);
        lab_done(0);
    }
    uint32_t rd  = (inst >> 7) & 31;
    uint32_t rs1 = (inst >> 15) & 31;
    neorv32_rte_context_put(rd, popcount_sw(neorv32_rte_context_get(rs1)));
    traps++;
}

int main(void)
{
    neorv32_rte_setup();
    neorv32_rte_handler_install(TRAP_CODE_I_ILLEGAL, illegal_instruction);
    lab_uart_setup();

    unsigned int x = 2463534242u;
    for (int i = 0; i < N; i++) {
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        data[i] = x;
    }

    uint32_t c0 = neorv32_cpu_csr_read(CSR_MCYCLE);
    int sw = 0;
    for (int i = 0; i < N; i++)
        sw += popcount_sw(data[i]);
    uint32_t c1 = neorv32_cpu_csr_read(CSR_MCYCLE);
    int hw = 0;
    for (int i = 0; i < N; i++)
        hw += popc(data[i]);
    uint32_t c2 = neorv32_cpu_csr_read(CSR_MCYCLE);

    neorv32_uart0_printf("software loop: %d bits, %u cycles\n", sw, c1 - c0);
    if (traps)
        neorv32_uart0_printf("first trap: mcause=%x mepc=%x mtval=%x\n",
                             first_mcause, first_mepc, first_mtval);
    neorv32_uart0_printf("popc:          %d bits, %u cycles, %d traps\n", hw, c2 - c1, traps);
    lab_done(sw == hw ? hw : 0);
}
