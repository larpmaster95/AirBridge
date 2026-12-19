#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <time.h>
extern int ab_timespec_export(struct timespec *,int);
int main(void) {
    struct timespec t;
    if(ab_timespec_export(&t,1)!=1||t.tv_nsec<0||t.tv_nsec>=1000000000L) return 1;
    if(ab_timespec_export(&t,-1)!=0||ab_timespec_export(NULL,1)!=0)return 2;
    puts("portable UTC fallback PASS");
    return 0;
}
