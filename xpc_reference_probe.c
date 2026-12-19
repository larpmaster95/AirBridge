/* macOS CI reference only; never included in target executables. */
#include "xpc_runtime.h"
#include <stdio.h>
typedef const char *(*name_fn)(const void *);
int main(void) {
    if(!ab_xpc_ready()) {fputs("Reference type constants unavailable\n",stderr);return 2;}
    name_fn native=(name_fn)ab_xpc_symbol("xpc_type_get_name");
    if(!native) {fputs("Reference name function unavailable\n",stderr);return 2;}
    for(size_t i=0;i<AB_XPC_COUNT;i++) {
        const char *label=native(ab_xpc_token(i));
        if(!label) return 2;
        printf("%s\t%s\n",ab_xpc_template[i].key,label);
    }
    return 0;
}
