/* Compile-only source. Deliberately has an unresolved observer; never link/run. */
#include <stddef.h>
extern void ab_frame_observe(void *,size_t);
#ifndef AB_FRAME_BYTES
#error Select a frame size
#endif
__attribute__((noinline)) void ab_stack_frame(void) {
    char frame[AB_FRAME_BYTES];
    ab_frame_observe(frame,sizeof frame);
}
