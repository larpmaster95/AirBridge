#define _POSIX_C_SOURCE 200809L
#ifdef __APPLE__
#define _DARWIN_C_SOURCE
#endif
#include "compat.h"
#include <stdio.h>
#include <string.h>
#include <dlfcn.h>
#include <unistd.h>
#include <sys/utsname.h>
#include <stddef.h>
struct candidate { const char *library; const char *symbol; int control; };
#include "candidates.h"
#define COUNT (sizeof(candidates)/sizeof(candidates[0]))

static int lookup(void *h, const char *name) {
    (void)dlerror();
    void *p = dlsym(h,name);
    const char *err=dlerror();
    return p != NULL && err == NULL;
}
static int audit(int verbose) {
    size_t n = 0, found = 0, missing = 0, unresolved = 0, controls_bad = 0, controls_ok = 0;
    while (n<COUNT) {
        const char *lib=candidates[n].library;
        int flags=RTLD_LAZY|RTLD_LOCAL;
#ifdef RTLD_FIRST
        flags |= RTLD_FIRST;
#endif
        void *h=dlopen(lib,flags);
        size_t lf=0,lm=0,lu=0,lc=0,lb=0;
        if (!h) printf("LIBRARY UNAVAILABLE %s\n", lib);
        do {
            const struct candidate *c=&candidates[n++];
            if (!h) { if(c->control) {lb++;} else {lu++;} continue; }
            int present=lookup(h,c->symbol);
            if(c->control) { if(present) lc++; else lb++; }
            else { if(present) lf++; else lm++; }
            if(verbose || (!c->control && present) || (c->control && !present))
                printf("  %s %s %s\n",c->control?"CONTROL":"CANDIDATE",present?"PRESENT":"MISSING",c->symbol);
        } while(n<COUNT && strcmp(lib,candidates[n].library)==0);
        if(h) dlclose(h);
        printf("LIBRARY %s candidates_present=%zu missing=%zu unresolved=%zu controls_ok=%zu controls_failed=%zu\n",lib,lf,lm,lu,lc,lb);
        found+=lf;missing+=lm;unresolved+=lu;controls_ok+=lc;controls_bad+=lb;
    }
    printf("TOTAL candidates_present=%zu missing=%zu unresolved=%zu controls_ok=%zu controls_failed=%zu\n",found,missing,unresolved,controls_ok,controls_bad);
    printf("AUDIT %s\n",(controls_bad||unresolved)?"PARTIAL: failed controls or unavailable libraries":"COMPLETE");
    /* A missing donor symbol is expected, not itself a probe failure. */
    return (controls_bad||unresolved)?2:0;
}
int main(int argc,char **argv) {
    struct utsname u;
    if(uname(&u)==0) printf("AirBridge R3 %s %s %s\n",u.sysname,u.release,u.machine);
    printf("PAGE_SIZE %ld\n",sysconf(_SC_PAGESIZE));
    int result=ab_clock_selftest();
    printf("APP_LOCAL_TIMESPEC_GET %s code=%d\n",result?"FAIL":"PASS",result);
    if(result) return 1;
    if(argc>1 && strcmp(argv[1],"--self-test")==0) return 0;
#ifndef __APPLE__
    printf("Host build: Apple-specific library audit is only useful on the target iPad.\n");
    if(argc<2 || strcmp(argv[1],"--host-audit")!=0) return 0;
#endif
    return audit(argc>1 && strcmp(argv[1],"--verbose")==0);
}
