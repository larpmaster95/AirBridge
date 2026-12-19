#ifndef AIRBRIDGE_COMPAT_H
#define AIRBRIDGE_COMPAT_H
#include <time.h>
/* Isolated app-local fallback, never injected into a system process. */
#define AB_TIME_UTC 1
int ab_timespec_get(struct timespec *ts, int base);
int ab_clock_selftest(void);
#endif
