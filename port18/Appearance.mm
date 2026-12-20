#import "Appearance.h"

// A small, main-thread trait store for iOS 12. UIKit is untouched.
// WebCore's scoped trait lifetime is compiled from the original 13.1 file.
@interface AB18Trait : NSObject
@property(nonatomic) NSInteger userInterfaceStyle;
@property(nonatomic) NSInteger userInterfaceLevel;
+ (AB18Trait *)currentTraitCollection;
+ (void)setCurrentTraitCollection:(AB18Trait *)collection;
+ (AB18Trait *)traitCollectionWithUserInterfaceStyle:(NSInteger)style;
+ (AB18Trait *)traitCollectionWithUserInterfaceLevel:(NSInteger)level;
+ (AB18Trait *)traitCollectionWithTraitsFromCollections:(NSArray<AB18Trait *> *)list;
@end

enum { ABLight=1, ABDark=2, ABBase=1, ABElevated=2 };
static AB18Trait *current;
@implementation AB18Trait
+ (AB18Trait *)currentTraitCollection {
    if(!current){
        current=[AB18Trait new];
        current.userInterfaceStyle=ABLight;
        current.userInterfaceLevel=ABBase;
    }
    return current;
}
+ (void)setCurrentTraitCollection:(AB18Trait *)collection{current=collection;}
+ (AB18Trait *)traitCollectionWithUserInterfaceStyle:(NSInteger)style{
    AB18Trait *t=[AB18Trait new];t.userInterfaceStyle=style;return t;
}
+ (AB18Trait *)traitCollectionWithUserInterfaceLevel:(NSInteger)level{
    AB18Trait *t=[AB18Trait new];t.userInterfaceLevel=level;return t;
}
+ (AB18Trait *)traitCollectionWithTraitsFromCollections:(NSArray<AB18Trait *> *)list{
    AB18Trait *result=[AB18Trait new];
    for(AB18Trait *item in list){
        if(item.userInterfaceStyle)result.userInterfaceStyle=item.userInterfaceStyle;
        if(item.userInterfaceLevel)result.userInterfaceLevel=item.userInterfaceLevel;
    }
    return result;
}
@end

template<typename T> struct RetainPtr {
    T *__strong object=nil;
    T *get() const {return object;}
    RetainPtr& operator=(T *p){object=p;return *this;}
};
namespace PAL { static inline Class getUITraitCollectionClass(){return [AB18Trait class];} }
#define OBJC_CLASS @class
#define WEBCORE_EXPORT
#define PLATFORM(name) 1
#define HAVE(name) 1
#define WTF_MAKE_NONCOPYABLE(T) T(const T&)=delete; T& operator=(const T&)=delete
#define UITraitCollection AB18Trait
#define UIUserInterfaceStyleDark ABDark
#define UIUserInterfaceStyleLight ABLight
#define UIUserInterfaceLevelBase ABBase
#define UIUserInterfaceLevelElevated ABElevated
#define WebCore AB18WebCore
#include "LocalCurrentTraitCollection.mm"
#undef WebCore

void ABWithAppearance(BOOL dark, BOOL elevated, void (^body)(BOOL,BOOL)){
    if(![NSThread isMainThread]||!body)return;
    AB18WebCore::LocalCurrentTraitCollection scope(dark,elevated);
    AB18Trait *t=[AB18Trait currentTraitCollection];
    body(t.userInterfaceStyle==ABDark,t.userInterfaceLevel==ABElevated);
}
BOOL ABCheckAppearance(void){
    if(![NSThread isMainThread])return NO;
    AB18Trait *before=[AB18Trait currentTraitCollection];
    for(int i=0;i<4;++i){
        bool dark=i&1,elevated=i&2;
        AB18WebCore::LocalCurrentTraitCollection scope(dark,elevated);
        AB18Trait *outer=[AB18Trait currentTraitCollection];
        if(scope.usingDarkAppearance()!=dark||scope.usingElevatedUserInterfaceLevel()!=elevated ||
           (outer.userInterfaceStyle==ABDark)!=dark||(outer.userInterfaceLevel==ABElevated)!=elevated)return NO;
        {
            AB18WebCore::LocalCurrentTraitCollection nested(before);
            if([AB18Trait currentTraitCollection]!=before)return NO;
        }
        if([AB18Trait currentTraitCollection]!=outer)return NO;
    }
    return [AB18Trait currentTraitCollection]==before;
}
