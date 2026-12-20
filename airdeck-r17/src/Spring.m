// iOS 12 SpringBoard only. No system file changes or background services.
#import "AB.h"
#import "Rules.h"
#import <objc/runtime.h>
#import <objc/message.h>

static NSString *const HUD=@"AirDeck17Slim";
static NSString *const Grid=@"AirDeck17Grid";
static NSString *const Dark=@"AirDeck17Dark";
static NSString *const Widget=@"AirDeck17Widget";
static NSString *const Quick=@"AirDeck17Quick";
static BOOL liveGrid,gridAvailable,hudAvailable,ccAvailable;
static char marker,ccMarker,panelKey;
static BOOL enabled(NSString *k){return [prefs() boolForKey:k];}
static IMP homeLayout,ccAppear,gridRows,showOnce,showDelay;
static BOOL install(Class cls,SEL s,IMP imp,IMP *original,char type,unsigned count){
    if(!cls || *original)return NO;
    Method m=class_getInstanceMethod(cls,s);
    if(!m||method_getNumberOfArguments(m)!=count+2)return NO;
    char t[20]={0};method_getReturnType(m,t,sizeof t);if(t[0]!=type)return NO;
    for(unsigned i=0;i<count;i++){
        method_getArgumentType(m,i+2,t,sizeof t);
        if(type=='Q'){if(t[0]!='q'&&t[0]!='Q')return NO;}
        else if(imp && s==@selector(viewDidAppear:)){if(t[0]!='B'&&t[0]!='c')return NO;}
        else if(i==0?t[0]!='@':t[0]!='d')return NO;
    }
    *original=method_getImplementation(m);
    if(!class_addMethod(cls,s,imp,method_getTypeEncoding(m)))
        *original=method_setImplementation(m,imp);
    return YES;
}
static BOOL unlocked(void) {
    Class cls=NSClassFromString(@"SBLockScreenManager");
    SEL shared=NSSelectorFromString(@"sharedInstance"),check=NSSelectorFromString(@"isUILocked");
    if(![cls respondsToSelector:shared])return NO;
    id lock=((id(*)(id,SEL))objc_msgSend)(cls,shared);
    return [lock respondsToSelector:check]&&!((BOOL(*)(id,SEL))objc_msgSend)(lock,check);
}
static NSUInteger rowCount(id obj,SEL sel,NSInteger orientation){
    NSUInteger n=((NSUInteger(*)(id,SEL,NSInteger))gridRows)(obj,sel,orientation);
    return rowsFor(n,liveGrid);
}
static UIView *track,*fill;
static NSUInteger sequence;
static BOOL slim(UIView *hud) {
    if(!enabled(HUD)||!NSThread.isMainThread||![hud isKindOfClass:NSClassFromString(@"SBVolumeHUDView")])return NO;
    UIWindow *window=UIApplication.sharedApplication.keyWindow;
    if(!window || window.hidden || window.bounds.size.width<300)return NO;
    SEL progress=NSSelectorFromString(@"progress");
    Method m=class_getInstanceMethod(object_getClass(hud),progress);
    if(!m||method_getNumberOfArguments(m)!=2)return NO;
    char type[16]={0};method_getReturnType(m,type,sizeof(type));
    double value;
    if(*type=='f')value=((float(*)(id,SEL))objc_msgSend)(hud,progress);
    else if(*type=='d')value=((double(*)(id,SEL))objc_msgSend)(hud,progress);
    else return NO;
    if(!isfinite(value))return NO;
    if(!track){
        track=[[UIView alloc]initWithFrame:CGRectMake(0,0,228,16)];
        track.userInteractionEnabled=NO;track.clipsToBounds=YES;track.layer.cornerRadius=8;
        track.backgroundColor=[UIColor colorWithWhite:.13 alpha:.94];
        fill=[UIView new];fill.backgroundColor=UIColor.whiteColor;fill.layer.cornerRadius=5;
        [track addSubview:fill];
    }
    track.center=CGPointMake(CGRectGetMidX(window.bounds),MAX(40,window.safeAreaInsets.top+20));
    fill.frame=CGRectMake(3,3,222*fraction(value),10);
    [window addSubview:track];NSUInteger serial=++sequence;
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW,1050*NSEC_PER_MSEC),dispatch_get_main_queue(),^{
        if(sequence==serial)[track removeFromSuperview];
    });
    return YES;
}
static void presentOnce(id self,SEL s,id v){
    if(!slim(v))((void(*)(id,SEL,id))showOnce)(self,s,v);
}
static void presentDelay(id self,SEL s,id v,double delay){
    if(!slim(v))((void(*)(id,SEL,id,double))showDelay)(self,s,v,delay);
}

@interface AB17Panel:UIView
@property(nonatomic,strong)UILabel *notice;
@property(nonatomic,strong)NSMutableArray *switches;
@property(nonatomic,strong)NSArray *keys;
@end
@implementation AB17Panel
-(instancetype)initWithFrame:(CGRect)frame {
    if(!(self=[super initWithFrame:frame]))return nil;
    self.layer.cornerRadius=22;self.layer.shadowOpacity=.24;self.layer.shadowRadius=16;
    _keys=@[HUD,Grid,Dark,Widget,Quick];_switches=[NSMutableArray array];
    NSArray *names=@[@"Slim volume bar",@"Add a Home row *",@"Dark panel",@"Home clock",@"Control Center button"];
    BOOL active[]={hudAvailable,gridAvailable,YES,YES,ccAvailable};
    for(int i=0;i<5;i++){
        UILabel *l=[[UILabel alloc]initWithFrame:CGRectMake(18,54+48*i,214,40)];
        l.text=names[i];l.font=[UIFont systemFontOfSize:16 weight:UIFontWeightMedium];l.alpha=active[i]?1:.45;
        [self addSubview:l];
        UISwitch *s=[[UISwitch alloc]initWithFrame:CGRectMake(242,58+48*i,0,0)];
        s.tag=i;s.enabled=active[i];s.on=active[i]&&enabled(_keys[i]);
        [s addTarget:self action:@selector(change:) forControlEvents:UIControlEventValueChanged];
        [self addSubview:s];[_switches addObject:s];
    }
    UILabel *title=[[UILabel alloc]initWithFrame:CGRectMake(18,9,180,40)];
    title.text=@"AirDeck";title.font=[UIFont boldSystemFontOfSize:23];[self addSubview:title];
    UIButton *close=[UIButton buttonWithType:UIButtonTypeSystem];close.frame=CGRectMake(232,8,65,40);
    [close setTitle:@"Done" forState:UIControlStateNormal];[close addTarget:self action:@selector(dismiss) forControlEvents:UIControlEventTouchUpInside];[self addSubview:close];
    _notice=[[UILabel alloc]initWithFrame:CGRectMake(18,288,280,64)];_notice.numberOfLines=3;_notice.font=[UIFont systemFontOfSize:14];[self addSubview:_notice];
    _notice.text=@"* Changes after a respring. Icon positions may shift. Dim controls are unavailable.";
    NSArray *actions=@[@"Blinker Fluid",@"Reset"];
    for(int i=0;i<2;i++){
        UIButton *b=[UIButton buttonWithType:UIButtonTypeSystem];b.frame=CGRectMake(10+150*i,355,140,44);
        [b setTitle:actions[i] forState:UIControlStateNormal];[b addTarget:self action:i?@selector(resetAll):@selector(browser) forControlEvents:UIControlEventTouchUpInside];
        [self addSubview:b];
    }
    [self paint];return self;
}
-(void)paint {
    BOOL d=enabled(Dark);
    self.backgroundColor=d?rgb(0x162033):UIColor.whiteColor;
    self.tintColor=rgb(d?0x8bcaff:0x095cc7);
    for(UIView *v in self.subviews)if([v isKindOfClass:UILabel.class])((UILabel *)v).textColor=d?UIColor.whiteColor:rgb(0x132349);
}
-(void)change:(UISwitch *)s{
    if(!unlocked()){[self dismiss];return;}
    [prefs() setBool:s.on forKey:_keys[s.tag]];[self paint];
    if(s.tag==1)_notice.text=@"A respring applies the grid change. Take a screenshot of your icon layout first.";
    if(s.tag==3||s.tag==4)_notice.text=@"Reopen Control Center or return Home to refresh.";
    [self.superview setNeedsLayout];
}
-(void)resetAll {
    for(NSString *k in _keys)[prefs() removeObjectForKey:k];
    for(UISwitch *s in _switches)[s setOn:NO animated:NO];
    [self paint];_notice.text=@"Switches reset. Respring to restore the stock row count. Icon positions may differ.";
    [self.superview setNeedsLayout];
}
-(void)browser {
    if(!unlocked()){[self dismiss];return;}
    UIApplication *app=UIApplication.sharedApplication;SEL launch=NSSelectorFromString(@"launchApplicationWithIdentifier:suspended:");
    if([app respondsToSelector:launch]){
        ((void(*)(id,SEL,id,BOOL))objc_msgSend)(app,launch,@"com.nodesclock.blinkerfluid.ios12",NO);
        [self dismiss];
    }else _notice.text=@"Open Blinker Fluid using its Home Screen icon.";
}
-(void)dismiss {
    UIView *v=self.superview;
    [self removeFromSuperview];objc_setAssociatedObject(v,&panelKey,nil,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
}
@end

@interface AB17Controls:NSObject
@end
@implementation AB17Controls
+(void)open:(id)source{
    if(!unlocked())return;
    UIView *host=[source isKindOfClass:UIGestureRecognizer.class]?[(UIGestureRecognizer *)source view]:[(UIView *)source superview];
    if(!host||host.bounds.size.width<315||host.bounds.size.height<415)return;
    AB17Panel *old=objc_getAssociatedObject(host,&panelKey);
    if(old){[old dismiss];return;}
    AB17Panel *p=[[AB17Panel alloc]initWithFrame:CGRectMake(0,0,314,408)];
    p.center=CGPointMake(CGRectGetMidX(host.bounds),CGRectGetMidY(host.bounds));
    p.autoresizingMask=UIViewAutoresizingFlexibleLeftMargin|UIViewAutoresizingFlexibleRightMargin|UIViewAutoresizingFlexibleTopMargin|UIViewAutoresizingFlexibleBottomMargin;
    objc_setAssociatedObject(host,&panelKey,p,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    [host addSubview:p];
}
@end
static void refresh(UILabel *label) {
    label.text=[NSDateFormatter localizedStringFromDate:NSDate.date dateStyle:NSDateFormatterShortStyle timeStyle:NSDateFormatterShortStyle];
}
static void home(UIView *v,SEL s){
    ((void(*)(id,SEL))homeLayout)(v,s);
    if(!v.window||v.bounds.size.width<400)return;
    UILabel *clock=objc_getAssociatedObject(v,&marker);
    if(!clock){
        UITapGestureRecognizer *g=[[UITapGestureRecognizer alloc]initWithTarget:AB17Controls.class action:@selector(open:)];
        g.numberOfTapsRequired=2;g.numberOfTouchesRequired=2;g.cancelsTouchesInView=NO;[v addGestureRecognizer:g];
        clock=[[UILabel alloc]initWithFrame:CGRectMake(0,23,188,24)];
        clock.font=[UIFont systemFontOfSize:13 weight:UIFontWeightSemibold];clock.textColor=UIColor.whiteColor;clock.textAlignment=NSTextAlignmentCenter;
        clock.backgroundColor=[UIColor colorWithWhite:.06 alpha:.75];clock.layer.cornerRadius=12;clock.clipsToBounds=YES;
        clock.userInteractionEnabled=NO;clock.hidden=YES;
        objc_setAssociatedObject(v,&marker,clock,OBJC_ASSOCIATION_RETAIN_NONATOMIC);[v addSubview:clock];
        __weak UILabel *weak=clock;
        [NSTimer scheduledTimerWithTimeInterval:15 repeats:YES block:^(NSTimer *t){
            UILabel *l=weak;if(!l){[t invalidate];return;}l.hidden=!enabled(Widget);if(!l.hidden&&l.window)refresh(l);
        }];
    }
    clock.hidden=!enabled(Widget);
    if(!clock.hidden){clock.center=CGPointMake(CGRectGetMidX(v.bounds),35);refresh(clock);}
}
static void centerShown(UIViewController *vc,SEL sel,BOOL animated) {
    ((void(*)(id,SEL,BOOL))ccAppear)(vc,sel,animated);
    UIButton *button=objc_getAssociatedObject(vc.view,&ccMarker);
    if(!enabled(Quick)||!unlocked()){button.hidden=YES;return;}
    if(!button){
        button=[UIButton buttonWithType:UIButtonTypeSystem];
        button.frame=CGRectMake(18,MAX(28,vc.view.safeAreaInsets.top+6),104,44);
        button.backgroundColor=rgb(0x162033);button.tintColor=UIColor.whiteColor;button.layer.cornerRadius=18;
        [button setTitle:@"AirDeck" forState:UIControlStateNormal];
        [button addTarget:AB17Controls.class action:@selector(open:) forControlEvents:UIControlEventTouchUpInside];
        [vc.view addSubview:button];objc_setAssociatedObject(vc.view,&ccMarker,button,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    }
    button.hidden=NO;
}
__attribute__((constructor)) static void startDeck(void){
    @autoreleasepool {
        if(![NSBundle.mainBundle.bundleIdentifier isEqual:@"com.apple.springboard"]||
           NSProcessInfo.processInfo.operatingSystemVersion.majorVersion!=12||
           UIDevice.currentDevice.userInterfaceIdiom!=UIUserInterfaceIdiomPad)return;
        Class house=NSClassFromString(@"SBIconContentView")?:NSClassFromString(@"SBRootFolderView");
        if(!install(house,@selector(layoutSubviews),(IMP)home,&homeLayout,'v',0))return;
        liveGrid=enabled(Grid);
        gridAvailable=install(object_getClass(NSClassFromString(@"SBRootIconListView")),NSSelectorFromString(@"iconRowsForInterfaceOrientation:"),(IMP)rowCount,&gridRows,'Q',1);
        Class hud=NSClassFromString(@"SBHUDController");
        BOOL first=install(hud,NSSelectorFromString(@"presentHUDView:"),(IMP)presentOnce,&showOnce,'v',1);
        BOOL second=install(hud,NSSelectorFromString(@"presentHUDView:autoDismissWithDelay:"),(IMP)presentDelay,&showDelay,'v',2);
        hudAvailable=(first||second)&&NSClassFromString(@"SBVolumeHUDView")!=Nil;
        ccAvailable=install(NSClassFromString(@"CCUIModularControlCenterOverlayViewController"),@selector(viewDidAppear:),(IMP)centerShown,&ccAppear,'v',1);
    }
}
