#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <sys/utsname.h>
#include "xpc_runtime.h"

extern int ab_r6_component(void);
extern int ab_r7_component(void);
extern int ab_r8_component(void);
extern int ab_stack_frame_test(size_t);
extern int ab_time(struct timespec *,int) __asm("_timespec_get");
extern Class ab_class(id) __asm("_objc_opt_class");
extern BOOL ab_kind(id,Class) __asm("_objc_opt_isKindOfClass");
extern id ab_self(id) __asm("_objc_opt_self");
typedef void *object_t;
typedef object_t (*make_data_fn)(const void *,size_t);
typedef const void *(*get_type_fn)(object_t);
typedef size_t (*get_length_fn)(object_t);
typedef const void *(*get_bytes_fn)(object_t);
typedef void (*release_fn)(object_t);
static unsigned checks,failures;
static void check(const char *label,int ok) {
    ++checks;if(!ok)++failures;
    printf("INTEGRATION %s %s\n",label,ok?"PASS":"FAIL");
}
static void cross_component(void) {
    @autoreleasepool {
        struct timespec t={0};
        check("CLOCK",ab_time(&t,1)==1 && t.tv_sec>0);
        NSString *original=[NSString stringWithFormat:@"AirBridge R9:%lld",(long long)t.tv_sec];
        check("OBJC_CLASS",ab_class(original)==[original class]);
        check("OBJC_KIND",ab_kind(original,[NSString class]));
        check("OBJC_SELF",ab_self(original)==original);
        NSData *payload=[original dataUsingEncoding:NSUTF8StringEncoding];
        check("FOUNDATION_DATA",payload && [payload length]>0 && [payload length]<256);
        make_data_fn make=(make_data_fn)ab_xpc_symbol("xpc_data_create");
        get_type_fn type=(get_type_fn)ab_xpc_symbol("xpc_get_type");
        get_length_fn length=(get_length_fn)ab_xpc_symbol("xpc_data_get_length");
        get_bytes_fn bytes=(get_bytes_fn)ab_xpc_symbol("xpc_data_get_bytes_ptr");
        release_fn release=(release_fn)ab_xpc_symbol("xpc_release");
        check("XPC_APIS",make && type && length && bytes && release);
        if(!make||!type||!length||!bytes||!release||!payload) return;
        object_t x=make([payload bytes],[payload length]);
        check("XPC_DATA_OBJECT",x!=NULL);
        if(!x)return;
        const void *token=type(x);
        const char *expected=NULL;
        for(size_t i=0;i<AB_XPC_COUNT;i++) if(!strcmp(ab_xpc_template[i].key,"data")) expected=ab_xpc_template[i].label;
        const char *label=ab_xpc_name(token);
        check("XPC_TYPE_NAME",label && expected && !strcmp(label,expected));
        size_t n=length(x);const void *p=bytes(x);
        check("XPC_LENGTH",n==[payload length]);
        int ok=p && n==[payload length] && memcmp(p,[payload bytes],n)==0;
        check("XPC_BYTES",ok);
        NSString *restored=ok?[[NSString alloc] initWithBytes:p length:n encoding:NSUTF8StringEncoding]:nil;
        check("FOUNDATION_ROUNDTRIP",restored && [restored isEqualToString:original]);
        [restored release];
        release(x);
    }
}
int main(void) {
    setvbuf(stdout,NULL,_IONBF,0);
    struct utsname u;
    if(uname(&u)==0) printf("AirBridge R9 integrated %s %s %s\n",u.sysname,u.release,u.machine);
#ifdef __ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__
    printf("COMPILED_MIN_IOS %d\n",__ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__);
#endif
    const char *names[]={"R6","R7","R8"};
    int (*stages[])(void)={ab_r6_component,ab_r7_component,ab_r8_component};
    unsigned passed=0;
    for(unsigned i=0;i<3;i++) {
        printf("BEGIN %s\n",names[i]);
        int rc=stages[i]();
        printf("COMPONENT %s %s code=%d\n",names[i],rc==0?"PASS":"FAIL",rc);
        if(rc==0)++passed;
    }
    cross_component();
    size_t frames[]={512,4096,8192,16384,32768,65536};
    for(size_t i=0;i<sizeof(frames)/sizeof(frames[0]);i++) {
        char name[32];
        snprintf(name,sizeof name,"STACK_%zu",frames[i]);
        check(name,ab_stack_frame_test(frames[i]));
    }
    int success=passed==3 && checks==17 && failures==0;
    printf("R9_RESULT %s stages=%u/3 integration_tests=%u failures=%u\n",success?"PASS":"FAIL",passed,checks,failures);
    return success?0:1;
}
