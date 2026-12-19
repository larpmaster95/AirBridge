#ifndef AB_XPC_MAP_H
#define AB_XPC_MAP_H
#include <stddef.h>
/* Default labels are for portable synthetic tests. Apple builds use
   labels measured against the CI host reference (not a 13.1 oracle). */
#define AB_XPC_TYPES(X) \
 X(null,"null") X(bool,"bool") X(int64,"int64") X(uint64,"uint64") \
 X(double,"double") X(date,"date") X(data,"data") X(string,"string") \
 X(uuid,"uuid") X(array,"array") X(dictionary,"dictionary")
#define COUNT_ONE(key,label) +1
enum { AB_XPC_COUNT = 0 AB_XPC_TYPES(COUNT_ONE) };
#undef COUNT_ONE
struct ab_xpc_entry { const char *symbol, *label, *key; const void *token; };
extern const struct ab_xpc_entry ab_xpc_template[AB_XPC_COUNT];
int ab_xpc_map_valid(const struct ab_xpc_entry *table,size_t n);
const char *ab_xpc_lookup(const struct ab_xpc_entry *table,size_t n,const void *token);
#endif
