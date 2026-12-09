#define N 64
unsigned int data[N];
#if HW
static inline unsigned int bswap(unsigned int x)
{
    unsigned int r;
    __asm__ (".insn r CUSTOM_0, 1, 0, %0, %1, x0" : "=r"(r) : "r"(x));
    return r;
}
#else
static unsigned int bswap(unsigned int x)
{
    return (x << 24) | ((x & 0xff00) << 8) | ((x >> 8) & 0xff00) | (x >> 24);
}
#endif
int main(void)
{
    unsigned int x = 2463534242u;
    for (int i = 0; i < N; i++) {
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        data[i] = x;
    }
    unsigned int h = 0;
    for (int i = 0; i < N; i++)
        h = (h << 1 | h >> 31) ^ bswap(data[i]);     /* rotate and mix: order matters */
    return (int)h;
}
