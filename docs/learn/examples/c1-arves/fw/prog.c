/* Lab C1: a C program for a CPU written in VHDL.
 * Computes the Fibonacci numbers F(0)..F(10) into an array in RAM and returns their sum.
 * Uses only RV32I: no multiply, no constants in ROM (the core can't load from ROM). */

#define N 11

int fib[N];                         /* .bss: placed in the data RAM, zero after reset */

static int __attribute__((noinline)) sum(const int *a, int n)
{
    int s = 0;
    for (int i = 0; i < n; i++)
        s += a[i];
    return s;
}

int main(void)
{
    fib[0] = 0;
    fib[1] = 1;
    for (int i = 2; i < N; i++)
        fib[i] = fib[i - 1] + fib[i - 2];
    return sum(fib, N);             /* 0+1+1+2+3+5+8+13+21+34+55 = 143 */
}
