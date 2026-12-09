/* Lab C2, last step: let the compiler choose the instruction.
 * __builtin_popcount is GCC's portable "count the 1-bits". What it becomes depends on -march. */

int count_bits(unsigned int x)
{
    return __builtin_popcount(x);
}
