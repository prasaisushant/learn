/* Compare pictures. Build it with:
 *     gcc -O3 -shared -fPIC -o similar.so similar.c
 *
 * Neither function can check whether the sizes are right.
 * That is the job of the Python module in front of it.
 */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

/* How different are two pictures? 0 means the same. */
uint64_t difference(const uint8_t *a, const uint8_t *b, size_t size)
{
    uint64_t total = 0;
    for (size_t i = 0; i < size; i++)
        total += abs(a[i] - b[i]);
    return total;
}

/* Which picture is most similar to the needle? The pictures lie one after
 * the other, each has `size` bytes, and there are `count` of them. */
long closest(const uint8_t *needle, const uint8_t *pictures, size_t size, size_t count)
{
    uint64_t best = UINT64_MAX;
    long place = -1;
    for (size_t n = 0; n < count; n++) {
        uint64_t total = difference(needle, pictures + n * size, size);
        if (total < best) {
            best = total;
            place = (long)n;
        }
    }
    return place;
}
