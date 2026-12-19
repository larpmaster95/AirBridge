#define _DARWIN_C_SOURCE
#include "xpc_runtime.h"
#include <pthread.h>
#include <dlfcn.h>
#include <string.h>
/* Resolve existing, public identity constants from the existing XPC library.
   No private object layout, remote services, IPC messages or trust changes. */
static pthread_once_t once=PTHREAD_ONCE_INIT;
static struct ab_xpc_entry entries[AB_XPC_COUNT];
static void *provider;
static int ready;
static void initialize(void) {
    int flags=RTLD_LAZY | RTLD_LOCAL;
#ifdef RTLD_FIRST
    flags |= RTLD_FIRST;
#endif
    provider=dlopen("/usr/lib/system/libxpc.dylib",flags);
    if(!provider) return;
    memcpy(entries,ab_xpc_template,sizeof entries);
    for(size_t i=0;i<AB_XPC_COUNT;i++)
        entries[i].token=dlsym(provider,entries[i].symbol);
    ready=ab_xpc_map_valid(entries,AB_XPC_COUNT);
    /* Keep handle open for the lifetime of this standalone test process. */
}
int ab_xpc_ready(void) {
    return pthread_once(&once,initialize)==0 && ready;
}
void *ab_xpc_symbol(const char *name) {
    if(pthread_once(&once,initialize)!=0 || !provider || !name) return NULL;
    return dlsym(provider,name);
}
const void *ab_xpc_token(size_t idx) {
    return ab_xpc_ready() && idx<AB_XPC_COUNT ? entries[idx].token : NULL;
}
const char *ab_xpc_name(const void *type) {
    return ab_xpc_ready() ? ab_xpc_lookup(entries,AB_XPC_COUNT,type) : NULL;
}
