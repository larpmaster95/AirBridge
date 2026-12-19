#ifndef AB_XPC_RUNTIME_H
#define AB_XPC_RUNTIME_H
#include "xpc_map.h"
int ab_xpc_ready(void);
void *ab_xpc_symbol(const char *name);
const void *ab_xpc_token(size_t idx);
#ifdef AB_EXPORT_XPC
__attribute__((visibility("default")))
const char *ab_xpc_name(const void *type) __asm("_xpc_type_get_name");
#else
const char *ab_xpc_name(const void *type);
#endif
#endif
