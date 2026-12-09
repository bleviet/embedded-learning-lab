/* Lab C1, experiment "limits": the same program, but the two start values come from a
 * constant table. The compiler puts `seed` into .rodata, next to the code in ROM.
 * On arves, loads only reach the data RAM, so the CPU could never read it.
 * The linker script refuses to build this (see the ASSERT lines in arves.ld). */

#define N 11

const int seed[2] = {0, 1};         /* .rodata: would be in ROM */
int fib[N];

int main(void)
{
    fib[0] = seed[0];
    fib[1] = seed[1];
    for (int i = 2; i < N; i++)
        fib[i] = fib[i - 1] + fib[i - 2];
    int s = 0;
    for (int i = 0; i < N; i++)
        s += fib[i];
    return s;
}
