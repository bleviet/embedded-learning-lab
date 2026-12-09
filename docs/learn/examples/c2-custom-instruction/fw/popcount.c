/* Lab C2: count the 1-bits in 64 pseudo-random words.
 * HW=0: in software (a loop).  HW=1: with the custom instruction popc. */

#define N 64

unsigned int data[N];                   /* .bss in the data RAM */

#if HW
/* popc rd, rs1: custom-0 opcode, R-type, funct3 = 0, funct7 = 0, rs2 unused (x0) */
static inline int popcount(unsigned int x)
{
    int n;
    __asm__ (".insn r CUSTOM_0, 0, 0, %0, %1, x0" : "=r"(n) : "r"(x));
    return n;
}
#else
/* clear the lowest 1-bit until none is left: one loop pass per 1-bit */
static int popcount(unsigned int x)
{
    int n = 0;
    while (x) {
        x &= x - 1;
        n++;
    }
    return n;
}
#endif

int main(void)
{
    unsigned int x = 2463534242u;       /* xorshift32: only shifts and xor, no multiply */
    for (int i = 0; i < N; i++) {
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        data[i] = x;
    }

    int total = 0;
    for (int i = 0; i < N; i++)
        total += popcount(data[i]);
    return total;
}
