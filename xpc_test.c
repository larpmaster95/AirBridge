#define _DARWIN_C_SOURCE
#include "xpc_runtime.h"
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/utsname.h>

typedef void *object_t;
typedef const void *(*get_type_fn)(object_t);
typedef void (*release_fn)(object_t);
typedef const char *(*name_fn)(const void *);
typedef object_t (*null_fn)(void);
typedef object_t (*bool_fn)(bool);
typedef object_t (*int64_fn)(int64_t);
typedef object_t (*uint64_fn)(uint64_t);
typedef object_t (*double_fn)(double);
typedef object_t (*data_fn)(const void *,size_t);
typedef object_t (*string_fn)(const char *);
typedef object_t (*uuid_fn)(const unsigned char *);
typedef object_t (*array_fn)(object_t const *,size_t);
typedef object_t (*dict_fn)(const char *const *,object_t const *,size_t);
static unsigned tests,failures;
static void check(const char *label,const char *detail,int ok) {
    tests++; if(!ok) failures++;
    printf("%s %s %s\n",label,detail,ok?"PASS":"FAIL");
}
static int equals(const char *a,const char *b) { return a && b && strcmp(a,b)==0; }
#define RESOLVE(typ,var,name) typ var=(typ)ab_xpc_symbol(name); \
    if(!var) {printf("API_SETUP_MISSING %s\n",name);return 2;}
int main(void) {
    setvbuf(stdout,NULL,_IONBF,0);
    struct utsname u;
    if(uname(&u)==0) printf("AirBridge R7 XPC %s %s %s\n",u.sysname,u.release,u.machine);
#ifdef __ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__
    printf("COMPILED_MIN_IOS %d\n",__ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__);
#endif
    if(!ab_xpc_ready()) {
        for(size_t i=0;i<AB_XPC_COUNT;i++)
            printf("TYPE_SYMBOL %s %s\n",ab_xpc_template[i].symbol,
                ab_xpc_symbol(ab_xpc_template[i].symbol)?"PRESENT":"MISSING");
        puts("TYPE_SETUP FAIL");return 2;
    }
    RESOLVE(get_type_fn,get_type,"xpc_get_type");
    RESOLVE(release_fn,release,"xpc_release");
    RESOLVE(null_fn,make_null,"xpc_null_create");
    RESOLVE(bool_fn,make_bool,"xpc_bool_create");
    RESOLVE(int64_fn,make_i64,"xpc_int64_create");
    RESOLVE(uint64_fn,make_u64,"xpc_uint64_create");
    RESOLVE(double_fn,make_double,"xpc_double_create");
    RESOLVE(int64_fn,make_date,"xpc_date_create");
    RESOLVE(data_fn,make_data,"xpc_data_create");
    RESOLVE(string_fn,make_string,"xpc_string_create");
    RESOLVE(uuid_fn,make_uuid,"xpc_uuid_create");
    RESOLVE(array_fn,make_array,"xpc_array_create");
    RESOLVE(dict_fn,make_dict,"xpc_dictionary_create");
#ifdef AB_HOST_REFERENCE
    RESOLVE(name_fn,native_name,"xpc_type_get_name");
#endif
    const unsigned char uuid[16]={1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16};
    const unsigned char bytes[]={1,2,3};
    const char *keys[]={"message"};
    object_t text=make_string("AirBridge");
    if(!text) {puts("STRING_SETUP FAIL");return 2;}
    const object_t values[]={text};
    object_t samples[AB_XPC_COUNT]={
        make_null(),make_bool(true),make_i64(-42),make_u64(42),
        make_double(0.5),make_date(0),make_data(bytes,sizeof bytes),text,
        make_uuid(uuid),make_array(values,1),make_dict(keys,values,1)
    };
    /* Only local objects are created; never send them to another service. */
    for(size_t i=0;i<AB_XPC_COUNT;i++) {
        const struct ab_xpc_entry *row=&ab_xpc_template[i];
        const void *type=samples[i]?get_type(samples[i]):NULL;
        const char *label=ab_xpc_name(type);
        check("TYPE",row->key,type && type==ab_xpc_token(i));
        check("LABEL",row->key,equals(label,row->label));
        check("STABLE",row->key,label && ab_xpc_name(type)==label);
#ifdef AB_HOST_REFERENCE
        const char *native=type?native_name(type):NULL;
        printf("REFERENCE %s native=%s local=%s\n",row->symbol,native?native:"(null)",label?label:"(null)");
        check("REFERENCE_MATCH",row->key,equals(native,label));
#endif
    }
    static int unrelated;
    check("UNKNOWN","null type",ab_xpc_name(NULL)==NULL);
    check("UNKNOWN","unrecognized token",ab_xpc_name(&unrelated)==NULL);
    for(size_t i=AB_XPC_COUNT;i>0;i--) if(samples[i-1]) release(samples[i-1]);
    printf("RESULT %s tests=%u failures=%u\n",failures?"FAIL":"PASS",tests,failures);
    return failures?1:0;
}
