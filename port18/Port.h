#pragma once
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Input and output have explicit lengths. No state is shared between calls. */
int ab13_entity(const char *name, size_t length, uint32_t out[2]);
int ab13_convert(unsigned codec, int to_utf8, const void *input, size_t count,
                 void *output,size_t capacity,size_t *produced);
const char *ab13_encoding(unsigned index);
unsigned ab13_verify_table(void);
unsigned ab13_verify_codecs(void);
#ifdef __cplusplus
}
#endif
