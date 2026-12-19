#include <stddef.h>
#include <assert.h>
#include <stdio.h>
extern int ab_stack_frame_test(size_t n);
int main(void) {
    size_t cases[]={512,4096,8192,16384,32768,65536};
    for(size_t i=0;i<sizeof(cases)/sizeof(cases[0]);i++) assert(ab_stack_frame_test(cases[i]));
    assert(!ab_stack_frame_test(0));
    puts("Portable stack-frame tests PASS");
    return 0;
}
