#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#include <stdio.h>
#include <time.h>
#include <sys/utsname.h>

/* The exact Mach-O names are resolved by our app-local dylib, not the
 * newer system runtime. The verifier checks their two-level ordinals. */
extern int ab_import_time(struct timespec *,int) __asm("_timespec_get");
extern Class ab_import_class(id) __asm("_objc_opt_class");
static Class overridden_class(id obj, SEL cmd) {
    (void)obj;(void)cmd;
    return objc_getClass("NSObject");
}
static unsigned failures=0;
static void check(const char *name, int ok) {
    printf("%s %s\n",name,ok?"PASS":"FAIL");
    if(!ok) failures++;
}
int main(void) {
    setvbuf(stdout,NULL,_IONBF,0);
    struct utsname u;
    if(uname(&u)==0) printf("AirBridge R5 %s %s %s\n",u.sysname,u.release,u.machine);
#ifdef __ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__
    printf("COMPILED_MIN_IOS %d\n",__ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__);
#endif
    @autoreleasepool {
        struct timespec t={0,0};
        check("TIMESPEC_GET_UTC", ab_import_time(&t,1)==1 && t.tv_nsec>=0 && t.tv_nsec<1000000000L && t.tv_sec>0);
        check("TIMESPEC_GET_BAD_BASE",ab_import_time(&t,-1)==0);
        Class ns=NSClassFromString(@"NSObject");
        if(!ns) {puts("Foundation unavailable");return 2;}
        id obj=class_createInstance(ns,0);
        check("OBJC_NIL",ab_import_class(nil)==Nil);
        check("OBJC_CLASS_RECEIVER",ab_import_class((id)ns)==ns);
        check("OBJC_INSTANCE",obj && ab_import_class(obj)==ns);
        if(obj) object_dispose(obj);
        Class custom=objc_allocateClassPair(ns,"AirBridgeR5Override",0);
        if(custom && class_addMethod(custom,sel_registerName("class"),(IMP)overridden_class,"#@:")) {
            objc_registerClassPair(custom);
            id instance=class_createInstance(custom,0);
            check("OBJC_OVERRIDDEN_CLASS",instance && ab_import_class(instance)==ns);
            if(instance)object_dispose(instance);
        } else {
            check("OBJC_OVERRIDE_SETUP",0);
        }
    }
    printf("RESULT %s failures=%u\n",failures?"FAIL":"PASS",failures);
    return failures?1:0;
}
