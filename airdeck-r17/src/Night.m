// An optional, independent theme for standard table views in a few Apple apps.
// No reading table content, no networking and no changes to the system palette.
#import "AB.h"
#import <objc/runtime.h>

static IMP originalCell,originalTable;
static BOOL neutral(UIColor *c,BOOL light) {
    CGFloat r,g,b,a;
    if(!c || ![c getRed:&r green:&g blue:&b alpha:&a] || a<.97)return NO;
    if(MAX(MAX(r,g),b)-MIN(MIN(r,g),b)>.10)return NO;
    return light?r>.80:r<.53;
}
static void applyTable(UITableView *table,SEL s) {
    ((void(*)(id,SEL))originalTable)(table,s);
    if(neutral(table.backgroundColor,YES))table.backgroundColor=rgb(0x10131d);
}
static void applyCell(UITableViewCell *c,SEL s){
    ((void(*)(id,SEL))originalCell)(c,s);
    if(![c isMemberOfClass:UITableViewCell.class] || c.selected||c.highlighted||c.backgroundView)return;
    if(!neutral(c.backgroundColor,YES) && ![c.backgroundColor isEqual:rgb(0x202634)])return;
    if(c.contentView.backgroundColor && CGColorGetAlpha(c.contentView.backgroundColor.CGColor)>.1)return;
    if(![c.backgroundColor isEqual:rgb(0x202634)])c.backgroundColor=rgb(0x202634);
    if(neutral(c.textLabel.textColor,NO))c.textLabel.textColor=rgb(0xf4f6fa);
    if(neutral(c.detailTextLabel.textColor,NO))c.detailTextLabel.textColor=rgb(0xb6c4d8);
}
static void hook(Class cls,IMP replacement,IMP *old) {
    SEL s=@selector(layoutSubviews);Method m=class_getInstanceMethod(cls,s);
    if(!m)return;*old=method_getImplementation(m);
    if(!class_addMethod(cls,s,replacement,method_getTypeEncoding(m)))*old=method_setImplementation(m,replacement);
}
__attribute__((constructor))static void nightStart(void){
    @autoreleasepool{
        if(NSProcessInfo.processInfo.operatingSystemVersion.majorVersion!=12)return;
        if(![@[@"com.apple.Preferences",@"com.apple.MobileAddressBook",@"com.apple.reminders",@"com.apple.DocumentsApp"] containsObject:NSBundle.mainBundle.bundleIdentifier])return;
        hook(UITableView.class,(IMP)applyTable,&originalTable);
        hook(UITableViewCell.class,(IMP)applyCell,&originalCell);
    }
}
