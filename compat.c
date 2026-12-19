#define _POSIX_C_SOURCE 200809L
#include "compat.h"
#include <stddef.h>

/* The C11 UTC wall-clock operation can be implemented using the existing
 * POSIX CLOCK_REALTIME interface. No new Mach message or syscall is needed. */
int ab_timespec_get(struct timespec *ts, int base) {
    if (!ts || base != AB_TIME_UTC) return 0;
    if (clock_gettime(CLOCK_REALTIME, ts) != 0) return 0;
    return base;
}
int ab_clock_selftest(void) {
    struct timespec t, now;
    if (ab_timespec_get(NULL, AB_TIME_UTC) != 0) return 1;
    if (ab_timespec_get(&t, -1) != 0) return 2;
    if (ab_timespec_get(&t, AB_TIME_UTC) != AB_TIME_UTC) return 3;
    if (t.tv_nsec < 0 || t.tv_nsec >= 1000000000L) return 4;
    if (clock_gettime(CLOCK_REALTIME, &now) != 0) return 5;
    /* Permit normal scheduling delay and small wall-clock corrections. */
    double delta = difftime(now.tv_sec, t.tv_sec);
    if (delta < -10 || delta > 10) return 6;
    return 0;
}
