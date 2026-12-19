/* Ordinary bounded C stack frames; compiled for the older deployment target
   with normal compiler protections. Not a replacement stack-probe helper. */
#include <stddef.h>
#include <stdint.h>
#define FRAME(N) \
    __attribute__((noinline)) static int frame_##N(void) { \
        volatile uint8_t a[N]; \
        for(size_t i=0;i<N;i++) a[i]=(uint8_t)(i*13u+7u); \
        for(size_t i=0;i<N;i++) if(a[i]!=(uint8_t)(i*13u+7u)) return 0; \
        return 1; \
    }
FRAME(512)
FRAME(4096)
FRAME(8192)
FRAME(16384)
FRAME(32768)
FRAME(65536)
int ab_stack_frame_test(size_t n) {
    switch(n) {
        case 512:return frame_512();
        case 4096:return frame_4096();
        case 8192:return frame_8192();
        case 16384:return frame_16384();
        case 32768:return frame_32768();
        case 65536:return frame_65536();
        default:return 0;
    }
}
