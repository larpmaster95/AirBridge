#import <objc/runtime.h>
#import <objc/message.h>
/* Process-local ordinary-message fallbacks. No modification of Apple's
   runtime or assumptions about its private class/object layouts. */
#define EXPORT __attribute__((visibility("default")))
EXPORT Class ab_class(id obj) __asm("_objc_opt_class");
EXPORT BOOL ab_kind(id obj, Class cls) __asm("_objc_opt_isKindOfClass");
EXPORT id ab_new(Class cls) __asm("_objc_opt_new");
EXPORT BOOL ab_responds(id obj, SEL sel) __asm("_objc_opt_respondsToSelector");
EXPORT id ab_self(id obj) __asm("_objc_opt_self");

Class ab_class(id obj) {
    if (!obj) return Nil;
    return ((Class (*)(id,SEL))objc_msgSend)(obj,sel_registerName("class"));
}
BOOL ab_kind(id obj, Class cls) {
    if (!obj) return NO;
    return ((BOOL (*)(id,SEL,Class))objc_msgSend)(obj,sel_registerName("isKindOfClass:"),cls);
}
id ab_new(Class cls) {
    if (!cls) return nil;
    /* Preserve the usual +new retained-result convention (MRC). */
    return ((id (*)(id,SEL))objc_msgSend)((id)cls,sel_registerName("new"));
}
BOOL ab_responds(id obj, SEL sel) {
    if (!obj) return NO;
    return ((BOOL (*)(id,SEL,SEL))objc_msgSend)(obj,sel_registerName("respondsToSelector:"),sel);
}
id ab_self(id obj) {
    if (!obj) return nil;
    return ((id (*)(id,SEL))objc_msgSend)(obj,sel_registerName("self"));
}
