#import <UIKit/UIKit.h>
#import <QuartzCore/QuartzCore.h>

static inline NSUserDefaults *prefs(void){return NSUserDefaults.standardUserDefaults;}
static inline BOOL night(void){return [prefs() boolForKey:@"Night"];}
static inline UIColor *rgb(unsigned c){
    return [UIColor colorWithRed:(c>>16)/255.0 green:((c>>8)&255)/255.0 blue:(c&255)/255.0 alpha:1];
}
static inline UIColor *background(void){return rgb(night()?0x10131d:0xeff2f8);}
static inline UIColor *card(void){return rgb(night()?0x202634:0xffffff);}
static inline UIColor *ink(void){return rgb(night()?0xf7f9fc:0x142039);}
static inline UIColor *accent(void){return rgb(night()?0x8bcaff:0x095cc7);}
static inline void alert(UIViewController *vc,NSString *title,NSString *text){
    UIAlertController *a=[UIAlertController alertControllerWithTitle:title message:text preferredStyle:UIAlertControllerStyleAlert];
    [a addAction:[UIAlertAction actionWithTitle:@"OK" style:UIAlertActionStyleDefault handler:nil]];
    [vc presentViewController:a animated:YES completion:nil];
}
static inline void shareItems(UIViewController *vc,NSArray *items,UIBarButtonItem *button){
    if(!items.count)return;
    UIActivityViewController *a=[[UIActivityViewController alloc]initWithActivityItems:items applicationActivities:nil];
    a.popoverPresentationController.barButtonItem=button;
    [vc presentViewController:a animated:YES completion:nil];
}
@interface ABToday : UITableViewController @end
@interface ABPhotos : UICollectionViewController @end
@interface ABMaps : UIViewController @end
@interface ABFiles : UITableViewController @end
@interface ABWeb : UIViewController @end
@interface ABTabs : UITabBarController
-(void)apply;
@end
