#import <objc/runtime.h>
#import <objc/message.h>
/* Implement only the ordinary 'class' message semantics. No optimized
 * private objc class layout, runtime modification, or global interposition. */
__attribute__((visibility("default")))
Class ab_objc_class_export(id obj) __asm("_objc_opt_class");
Class ab_objc_class_export(id obj) {
    if (!obj) return Nil;
    typedef Class (*ClassMessage)(id, SEL);
    ClassMessage send = (ClassMessage)objc_msgSend;
    return send(obj, sel_registerName("class"));
}
