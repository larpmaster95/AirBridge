/* Read-only symbol availability diagnostic. Does not call candidate APIs. */
#define _DARWIN_C_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include <sys/utsname.h>
struct candidate { const char *provider,*symbol,*origin; int control; };
#include "audit_candidates.h"

static int present(void *handle,const char *symbol) {
    (void)dlerror();
    void *p=dlsym(handle,symbol);
    const char *e=dlerror();
    return p!=NULL && e==NULL;
}
int main(void) {
    struct utsname u;
    if(uname(&u)==0) printf("AirBridge R6 audit %s %s %s\n",u.sysname,u.release,u.machine);
    size_t found=0,global=0,missing=0,unknown=0,ok=0,bad=0;
    const char *previous=NULL; void *h=NULL;
    for(size_t i=0;i<sizeof(candidates)/sizeof(candidates[0]);i++) {
        const struct candidate *c=&candidates[i];
        if(!previous || strcmp(previous,c->provider)!=0) {
            if(h) dlclose(h);
            previous=c->provider;
            int flags=RTLD_LAZY|RTLD_LOCAL;
#ifdef RTLD_FIRST
            flags|=RTLD_FIRST;
#endif
            h=dlopen(previous,flags);
            printf("PROVIDER %s %s\n",previous,h?"OPEN":"UNAVAILABLE");
        }
        int p=h && present(h,c->symbol);
        int g=present(RTLD_DEFAULT,c->symbol);
        const char *state=p?"PROVIDER_PRESENT":g?"GLOBAL_ONLY":h?"NOT_FOUND":"UNKNOWN";
        if(c->control) {if(p||g) ++ok; else ++bad;}
        else if(p) ++found;
        else if(g) ++global;
        else if(h) ++missing;
        else ++unknown;
        printf("%s %s %s %s\n",c->control?"CONTROL":"CANDIDATE",state,c->origin,c->symbol);
    }
    if(h) dlclose(h);
    printf("TOTAL provider=%zu global_only=%zu not_found=%zu unknown=%zu controls_ok=%zu controls_failed=%zu\n",
           found,global,missing,unknown,ok,bad);
    printf("AUDIT %s\n",bad||unknown?"PARTIAL":"COMPLETE");
    return bad||unknown?2:0;
}
