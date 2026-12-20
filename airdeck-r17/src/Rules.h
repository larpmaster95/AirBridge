#pragma once
#include <math.h>
static inline unsigned long rowsFor(unsigned long rows,int enabled) {
    return enabled && rows>=3 && rows<7 ? rows+1 : rows;
}
static inline double fraction(double p) {
    return isfinite(p) ? (p<0?0:(p>1?1:p)) : 0;
}
