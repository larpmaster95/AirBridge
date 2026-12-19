/* Look up only; never call any candidate or control, nor change settings. */
#define _DARWIN_C_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <sys/utsname.h>
#include <stddef.h>

struct provider_group { const char *path,*control; const char *names[12]; };
#include "provider_groups.h"
static int present(void *h,const char *symbol) {
    if(!h) return 0;
    (void)dlerror();
    void *p=dlsym(h,symbol);
    const char *err=dlerror();
    return p && !err;
}
int main(void) {
    struct utsname u;
    if(uname(&u)==0) printf("AirBridge R8 direct audit %s %s %s\n",u.sysname,u.release,u.machine);
    size_t found=0,missing=0,unknown=0,global_only=0,ok=0,bad=0;
    for(size_t i=0;i<sizeof(groups)/sizeof(groups[0]);i++) {
        const struct provider_group *group=&groups[i];
        int flags=RTLD_LAZY|RTLD_LOCAL;
#ifdef RTLD_FIRST
        flags|=RTLD_FIRST;
#endif
        void *h=dlopen(group->path,flags);
#ifdef RTLD_FIRST
        int controlled=present(h,group->control);
#else
        /* Do not interpret indirect resolution as a direct provider test. */
        int controlled=0;
#endif
        printf("PROVIDER %s %s\n",group->path,h?"OPEN":"UNAVAILABLE");
        printf("CONTROL %s %s\n",group->control,controlled?"PASS":"FAIL");
        if(controlled) ++ok; else ++bad;
        for(size_t j=0;group->names[j];j++) {
            const char *name=group->names[j];
            int direct=controlled && present(h,name);
            int global=present(RTLD_DEFAULT,name);
            const char *state;
            if(direct) {state="DIRECT_PRESENT";++found;}
            else if(global) {state="GLOBAL_PRESENT";++global_only;}
            else if(controlled) {state="NOT_FOUND";++missing;}
            else {state="INDETERMINATE";++unknown;}
            printf("CANDIDATE %s %s\n",state,name);
        }
        if(h) dlclose(h);
    }
    printf("TOTAL direct=%zu global_only=%zu not_found=%zu indeterminate=%zu controls_ok=%zu controls_failed=%zu\n",
           found,global_only,missing,unknown,ok,bad);
    printf("AUDIT %s\n",bad||unknown?"PARTIAL":"COMPLETE");
    return bad||unknown?2:0;
}
