/* Lab C1, experiment "limits": one multiplication.
 * RV32I has no multiply instruction (that is the "M" extension), so GCC calls a helper
 * function, __mulsi3, from its support library libgcc. We link without any library
 * (-nostdlib), so the link fails with "undefined reference to `__mulsi3'". */

int main(void)
{
    volatile int a = 6, b = 7;      /* volatile: GCC must not compute 6 * 7 itself */
    return a * b;
}
