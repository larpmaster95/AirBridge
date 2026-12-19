#include "xpc_map.h"
#ifdef AB_USE_REFERENCE_LABELS
#include "xpc_reference_labels.h"
#define LABEL(key,default_label) AB_LABEL_##key
#else
#define LABEL(key,default_label) default_label
#endif
#define ROW(key,label) {"_xpc_type_" #key,LABEL(key,label),#key,NULL},
const struct ab_xpc_entry ab_xpc_template[AB_XPC_COUNT] = { AB_XPC_TYPES(ROW) };
#undef ROW
int ab_xpc_map_valid(const struct ab_xpc_entry *table,size_t n) {
    if (!table || !n) return 0;
    for (size_t i=0;i<n;i++) {
        if (!table[i].token || !table[i].symbol || !table[i].label || !table[i].key) return 0;
        for (size_t j=0;j<i;j++) if (table[i].token==table[j].token) return 0;
    }
    return 1;
}
const char *ab_xpc_lookup(const struct ab_xpc_entry *table,size_t n,const void *token) {
    if (!table || !token) return NULL;
    for (size_t i=0;i<n;i++) if (table[i].token==token) return table[i].label;
    return NULL;
}
