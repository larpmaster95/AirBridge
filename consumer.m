#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#include <stdio.h>
#include <time.h>
#include <sys/utsname.h>

/* Explicit imports ensure that the exact bridge labels are tested even
   when the compiler chooses not to emit an optimized call itself. */
extern int ab_time(struct timespec *,int) __asm("_timespec_get");
extern Class ab_class(id) __asm("_objc_opt_class");
extern BOOL ab_kind(id,Class) __asm("_objc_opt_isKindOfClass");
extern id ab_new(Class) __asm("_objc_opt_new");
extern BOOL ab_responds(id,SEL) __asm("_objc_opt_respondsToSelector");
extern id ab_self(id) __asm("_objc_opt_self");

@interface AirBridgeParent : NSObject
@end
@implementation AirBridgeParent
@end
@interface AirBridgeChild : AirBridgeParent
@end
@implementation AirBridgeChild
@end
/* Deliberately unusual overrides to detect accidental fast-path behavior. */
@interface AirBridgeOverride : NSObject
@end
@implementation AirBridgeOverride
- (Class)class { return [AirBridgeParent class]; }
- (BOOL)isKindOfClass:(Class)c { (void)c; return NO; }
- (BOOL)respondsToSelector:(SEL)s { (void)s; return NO; }
- (instancetype)self { return nil; }
+ (instancetype)new { return nil; }
@end

static unsigned tests=0, failures=0;
static void check(const char *label,int ok) {
    ++tests; if(!ok) ++failures;
    printf("%s %s\n",label,ok?"PASS":"FAIL");
}
int main(void) {
    setvbuf(stdout,NULL,_IONBF,0);
    struct utsname u;
    if(uname(&u)==0) printf("AirBridge R6 %s %s %s\n",u.sysname,u.release,u.machine);
#ifdef __ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__
    printf("COMPILED_MIN_IOS %d\n",__ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__);
#endif
    @autoreleasepool {
        struct timespec t={0,0};
        check("TIME_UTC",ab_time(&t,1)==1 && t.tv_sec>0 && t.tv_nsec>=0 && t.tv_nsec<1000000000L);
        check("TIME_BAD_BASE",ab_time(&t,-1)==0);
        check("TIME_NULL",ab_time(NULL,1)==0);
        Class parent=objc_getClass("AirBridgeParent"), child=objc_getClass("AirBridgeChild");
        Class other=objc_getClass("NSString"), override=objc_getClass("AirBridgeOverride");
        if(!parent || !child || !other || !override) {puts("CLASS_SETUP FAIL");return 2;}
        SEL description=sel_registerName("description"), nonexistent=sel_registerName("airbridgeNeverImplemented");
        id instance=[[AirBridgeChild alloc] init];
        id weird=[[AirBridgeOverride alloc] init];
        if(!instance || !weird) {puts("INSTANCE_SETUP FAIL");return 2;}
        check("CLASS_NIL",ab_class(nil)==Nil);
        check("CLASS_CLASS",ab_class((id)child)==child);
        check("CLASS_INSTANCE",ab_class(instance)==child);
        check("CLASS_OVERRIDE",ab_class(weird)==parent);
        check("KIND_NIL",!ab_kind(nil,parent));
        check("KIND_EXACT",ab_kind(instance,child));
        check("KIND_PARENT",ab_kind(instance,parent));
        check("KIND_UNRELATED",!ab_kind(instance,other));
        check("KIND_OVERRIDE",!ab_kind(weird,objc_getClass("NSObject")));
        check("KIND_CLASS_RECEIVER",ab_kind((id)child,parent)==[(id)child isKindOfClass:parent]);
        check("RESPONDS_NIL",!ab_responds(nil,description));
        check("RESPONDS_YES",ab_responds(instance,description));
        check("RESPONDS_NO",!ab_responds(instance,nonexistent));
        check("RESPONDS_OVERRIDE",!ab_responds(weird,description));
        check("RESPONDS_CLASS",ab_responds((id)child,sel_registerName("alloc")));
        check("SELF_NIL",ab_self(nil)==nil);
        check("SELF_INSTANCE",ab_self(instance)==instance);
        check("SELF_CLASS",ab_self((id)child)==(id)child);
        check("SELF_OVERRIDE",ab_self(weird)==nil);
        check("NEW_NIL",ab_new(Nil)==nil);
        id made=ab_new(child);
        check("NEW_CLASS",made && object_getClass(made)==child);
        [made release];
        check("NEW_OVERRIDE",ab_new(override)==nil);
        /* Ordinary source-level messages; the SDK/compiler chooses how
           to lower them. The build saves that object's undefined names. */
        check("NATURAL_CLASS",[instance class]==child);
        check("NATURAL_KIND",[instance isKindOfClass:parent]);
        check("NATURAL_RESPONDS",[instance respondsToSelector:description]);
        check("NATURAL_SELF",[instance self]==instance);
        id natural=[AirBridgeChild new];
        check("NATURAL_NEW",natural && object_getClass(natural)==child);
        [natural release];
        [instance release];
        [weird release];
    }
    printf("RESULT %s tests=%u failures=%u\n",failures?"FAIL":"PASS",tests,failures);
    return failures?1:0;
}
