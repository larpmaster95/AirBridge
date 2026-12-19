#define _DEFAULT_SOURCE 1
#define _DARWIN_C_SOURCE 1
#include "compat_rpmatch.h"
#include <dlfcn.h>
#include <locale.h>
#include <stdio.h>
#include <string.h>
#include <sys/utsname.h>

typedef int (*match_fn)(const char *);
struct fixture { const char *response; int expected; };
static const struct fixture cases[] = {
    {"yes",1},{"YES",1},{"y",1},{"Y",1},{"yno",1},
    {"no",0},{"NO",0},{"n",0},{"N",0},{"never",0},
    {"",-1},{"maybe",-1},{" yes",-1},{" no",-1},{"1",-1},
    {"? ",-1},{"\tY",-1},{"\n",-1},{"123",-1},{"oui",-1}
};
static unsigned tests, failures;
static void check(const char *label, unsigned id, int actual, int expected) {
    ++tests;
    if(actual != expected) ++failures;
    printf("%s %u %s actual=%d expected=%d\n",label,id,
           actual==expected?"PASS":"FAIL",actual,expected);
}
static int selftest(int reference) {
    struct utsname u;
    if (uname(&u)==0) printf("AirBridge R11 locale %s %s %s\n",u.sysname,u.release,u.machine);
#ifdef __ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__
    printf("COMPILED_MIN_IOS %d\n",__ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__);
#endif
    if(!setlocale(LC_ALL,"C")) return 2;
    unsigned n=sizeof(cases)/sizeof(cases[0]);
    for(unsigned i=0;i<n;++i)
        check("C_LOCALE",i,ab_rpmatch(cases[i].response),cases[i].expected);
    check("NULL_INPUT",0,ab_rpmatch(NULL),-1);
    if(reference) {
#ifdef AB_EXPORT_RPMATCH
        puts("REFERENCE host-only"); return 2;
#else
        match_fn native=(match_fn)dlsym(RTLD_DEFAULT,"rpmatch");
        if(!native) {
            puts("REFERENCE UNAVAILABLE"); return 2;
        }
        const char *locales[]={"C","en_US.UTF-8","fr_FR.UTF-8","de_DE.UTF-8"};
        const char *responses[]={"yes","YES","no","NO","oui","non","ja","nein","", "maybe"," y","O","J","n","?"};
        for(unsigned l=0;l<sizeof(locales)/sizeof(locales[0]);++l) {
            if(!setlocale(LC_ALL,locales[l])) {
                printf("REFERENCE_LOCALE %s SKIP unavailable\n",locales[l]); continue;
            }
            printf("REFERENCE_LOCALE %s\n",locales[l]);
            for(unsigned i=0;i<sizeof(responses)/sizeof(responses[0]);++i)
                check("NATIVE_COMPARE",i,ab_rpmatch(responses[i]),native(responses[i]));
        }
 #endif
    }
    printf("R11_RESULT %s tests=%u failures=%u\n",failures?"FAIL":"PASS",tests,failures);
    return failures?1:0;
}
int main(int argc,char **argv) {
    if(argc==1 || (argc==2 && !strcmp(argv[1],"--self-test"))) return selftest(0);
    if(argc==2 && !strcmp(argv[1],"--reference")) return selftest(1);
    if(argc==3 && !strcmp(argv[1],"--classify")) {
        if(!setlocale(LC_ALL,"")) return 2;
        int result=ab_rpmatch(argv[2]);
        printf("%d %s\n",result,result==1?"yes":result==0?"no":"unrecognized");
        return 0;
    }
    fprintf(stderr,"usage: %s [--self-test | --reference | --classify RESPONSE]\n",argv[0]);
    return 2;
}
