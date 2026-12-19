#include "xpc_map.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    struct ab_xpc_entry entries[AB_XPC_COUNT];
    static int tokens[AB_XPC_COUNT],other;
    memcpy(entries,ab_xpc_template,sizeof entries);
    assert(!ab_xpc_map_valid(entries,AB_XPC_COUNT));
    for(size_t i=0;i<AB_XPC_COUNT;i++) entries[i].token=&tokens[i];
    assert(ab_xpc_map_valid(entries,AB_XPC_COUNT));
    for(size_t i=0;i<AB_XPC_COUNT;i++) {
        assert(strcmp(ab_xpc_lookup(entries,AB_XPC_COUNT,&tokens[i]),entries[i].label)==0);
        assert(ab_xpc_lookup(entries,AB_XPC_COUNT,&tokens[i])==entries[i].label);
    }
    assert(!ab_xpc_lookup(entries,AB_XPC_COUNT,NULL));
    assert(!ab_xpc_lookup(entries,AB_XPC_COUNT,&other));
    assert(!ab_xpc_lookup(NULL,AB_XPC_COUNT,&other));
    entries[1].token=entries[0].token;
    assert(!ab_xpc_map_valid(entries,AB_XPC_COUNT));
    puts("Portable XPC identity-map tests PASS (synthetic tokens; not Apple runtime)");
    return 0;
}
