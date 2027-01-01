#include <stddef.h>

extern void *__libc_malloc(size_t);
size_t fail_lo = 0, fail_hi = 0;

void *malloc(size_t n)
{
    if (fail_lo && n >= fail_lo && n <= fail_hi)
        return NULL;
    return __libc_malloc(n);
}
