/* Compile-only investigation. Never linked or executed on the device.
   An opaque consumer prevents the optimizer removing these stack objects. */
#include <stddef.h>
extern void ab_observe_buffer(void *p,size_t n);
__attribute__((noinline)) void ab_small_frame(void) {
    char data[512];
    ab_observe_buffer(data,sizeof data);
}
__attribute__((noinline)) void ab_large_frame(void) {
    char data[32768];
    ab_observe_buffer(data,sizeof data);
}
