#define _POSIX_C_SOURCE 200809L
#include <stddef.h>
#include <time.h>
#ifdef __APPLE__
/* Only exported by our private experiment library; never installed globally. */
__attribute__((visibility("default")))
int ab_timespec_export(struct timespec *ts, int base) __asm("_timespec_get");
#else
int ab_timespec_export(struct timespec *ts, int base);
#endif
int ab_timespec_export(struct timespec *ts, int base) {
    if (base != 1 || !ts || clock_gettime(CLOCK_REALTIME, ts) != 0) return 0;
    return base;
}
