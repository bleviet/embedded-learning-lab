/* Lab H1, step 4: the price of the copy. The CPU and a DMA device share one word
 * (offset 0x100 of the external memory). The cache keeps a copy of it, and the
 * device does not know about that copy.
 *   a) The CPU writes 111. The write-back cache keeps it; memory still holds 0.
 *   b) After a flush (fence w,w) the device sees 111.
 *   c) The device writes 222 into memory. The CPU still reads its old copy.
 *   d) After an invalidate (fence r,r) the CPU reads 222. */
#include "lab.h"

#define DMA_READ  1u
#define DMA_WRITE 2u
#define W (0x100 / 4)

int main(void)
{
    lab_uart_setup();
    lab_counters_setup();
    lab_cache_clear();

    neorv32_uart0_printf("a) CPU writes 111 through the cache\n");
    CACHED[W] = 111;
    lab_dma(DMA_READ);

    neorv32_uart0_printf("b) CPU flushes (fence w,w)\n");
    lab_cache_flush();
    lab_dma(DMA_READ);

    neorv32_uart0_printf("c) device writes 222, CPU reads again\n");
    lab_dma(DMA_WRITE);
    uint32_t old = CACHED[W];
    uint32_t mem = UNCACHED[W];
    neorv32_uart0_printf("   CPU reads %u through the cache, %u around it\n", old, mem);

    neorv32_uart0_printf("d) CPU invalidates (fence r,r) and reads again\n");
    lab_cache_invalidate();
    uint32_t now = CACHED[W];
    neorv32_uart0_printf("   CPU reads %u through the cache\n", now);

    lab_done(old == 111 ? now : 0);
}
