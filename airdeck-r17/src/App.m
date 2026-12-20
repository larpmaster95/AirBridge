#import "AB.h"

@interface ABTabs ()
@property(nonatomic,strong) UIView *pad;
@property(nonatomic,strong) UIView *cursor;
@property(nonatomic,strong) UILabel *clock;
@property(nonatomic,strong) NSTimer *timer;
@end
@implementation ABTabs
-(void)viewDidLoad {
    [super viewDidLoad];
    NSMutableArray *vcs=[NSMutableArray array];
    NSArray *items=@[@"Today",@"Photos",@"Maps",@"Files",@"Web"];
    NSArray *icons=@[@(UITabBarSystemItemFeatured),@(UITabBarSystemItemFavorites),@(UITabBarSystemItemSearch),@(UITabBarSystemItemDownloads),@(UITabBarSystemItemBookmarks)];
    int i=0;
    for(UIViewController *c in @[[[ABToday alloc]initWithStyle:UITableViewStyleGrouped],
      [[ABPhotos alloc]initWithCollectionViewLayout:[UICollectionViewFlowLayout new]],
      [ABMaps new],[[ABFiles alloc]initWithStyle:UITableViewStyleGrouped],[ABWeb new]]){
        c.title=items[i];
        UINavigationController *nav=[[UINavigationController alloc]initWithRootViewController:c];
        nav.navigationBar.translucent=NO;
        nav.tabBarItem=[[UITabBarItem alloc]initWithTabBarSystemItem:[icons[i] integerValue] tag:i];
        nav.tabBarItem=[[UITabBarItem alloc]initWithTitle:items[i] image:nav.tabBarItem.image tag:i];
        [vcs addObject:nav]; i++;
    }
    self.tabBar.translucent=NO;
    self.viewControllers=vcs;
    [self apply];
}
-(void)apply {
    self.view.tintColor=accent();
    self.tabBar.barTintColor=card();
    self.tabBar.tintColor=accent();
    for(UINavigationController *n in self.viewControllers){
        n.navigationBar.barStyle=night()?UIBarStyleBlack:UIBarStyleDefault;
        n.navigationBar.barTintColor=card();
        n.navigationBar.titleTextAttributes=@{NSForegroundColorAttributeName:ink()};
    }
    [self setNeedsStatusBarAppearanceUpdate];
}
-(UIStatusBarStyle)preferredStatusBarStyle {return night()?UIStatusBarStyleLightContent:UIStatusBarStyleDefault;}
-(void)togglePad {
    if(_pad){[_pad removeFromSuperview];[_cursor removeFromSuperview];_pad=nil;_cursor=nil;return;}
    CGRect r=self.view.bounds;
    _cursor=[[UIView alloc]initWithFrame:CGRectMake(0,0,22,22)];
    _cursor.center=CGPointMake(CGRectGetMidX(r),CGRectGetMidY(r));
    _cursor.backgroundColor=[accent() colorWithAlphaComponent:.7];
    _cursor.layer.cornerRadius=11;_cursor.layer.borderWidth=2;
    _cursor.layer.borderColor=UIColor.whiteColor.CGColor;
    _cursor.userInteractionEnabled=NO;
    [self.view addSubview:_cursor];
    _pad=[[UIView alloc]initWithFrame:CGRectMake(CGRectGetWidth(r)-219,CGRectGetHeight(r)-224,200,142)];
    _pad.backgroundColor=[rgb(0x273754) colorWithAlphaComponent:.93];
    _pad.layer.cornerRadius=20;
    _pad.autoresizingMask=UIViewAutoresizingFlexibleLeftMargin|UIViewAutoresizingFlexibleTopMargin;
    UIButton *close=[UIButton buttonWithType:UIButtonTypeSystem];
    close.frame=CGRectMake(0,0,200,38);
    [close setTitle:@"Close trackpad" forState:UIControlStateNormal];
    close.tintColor=UIColor.whiteColor;
    [close addTarget:self action:@selector(togglePad) forControlEvents:UIControlEventTouchUpInside];
    [_pad addSubview:close];
    UIView *surface=[[UIView alloc]initWithFrame:CGRectMake(0,38,200,104)];
    [_pad addSubview:surface];
    [surface addGestureRecognizer:[[UIPanGestureRecognizer alloc]initWithTarget:self action:@selector(movePointer:)]];
    [surface addGestureRecognizer:[[UITapGestureRecognizer alloc]initWithTarget:self action:@selector(clickPointer)]];
    [self.view addSubview:_pad];
}
-(void)movePointer:(UIPanGestureRecognizer *)g {
    CGPoint d=[g translationInView:self.view],p=_cursor.center;
    [g setTranslation:CGPointZero inView:self.view];
    _cursor.center=CGPointMake(MAX(1,MIN(self.view.bounds.size.width-1,p.x+d.x*2.3)),
                               MAX(1,MIN(self.view.bounds.size.height-1,p.y+d.y*2.3)));
}
-(void)clickPointer {
    UIView *v=[self.view hitTest:_cursor.center withEvent:nil];
    while(v && v!=self.view){
        if([v isKindOfClass:UIButton.class] || [v isKindOfClass:UISwitch.class]){
            if([v isKindOfClass:UISwitch.class]){
                UISwitch *s=(UISwitch *)v;[s setOn:!s.on animated:YES];[s sendActionsForControlEvents:UIControlEventValueChanged];
            }else [(UIButton *)v sendActionsForControlEvents:UIControlEventTouchUpInside];
            return;
        }
        if([v isKindOfClass:UITableViewCell.class]){
            UITableViewCell *c=(id)v;
            while(v && ![v isKindOfClass:UITableView.class])v=v.superview;
            UITableView *t=(id)v;
            NSIndexPath *p=[t indexPathForCell:c];
            if(p && [t.delegate respondsToSelector:@selector(tableView:didSelectRowAtIndexPath:)])
                [t.delegate tableView:t didSelectRowAtIndexPath:p];
            return;
        }
        if([v isKindOfClass:UICollectionViewCell.class]){
            UICollectionViewCell *c=(id)v;
            while(v && ![v isKindOfClass:UICollectionView.class])v=v.superview;
            UICollectionView *t=(id)v;
            NSIndexPath *p=[t indexPathForCell:c];
            if(p && [t.delegate respondsToSelector:@selector(collectionView:didSelectItemAtIndexPath:)])
                [t.delegate collectionView:t didSelectItemAtIndexPath:p];
            return;
        }
        v=v.superview;
    }
}
@end

@interface ABToday ()
@property(nonatomic,strong) NSTimer *tick;
@end
@implementation ABToday
-(void)viewDidLoad {
    [super viewDidLoad];
    self.navigationItem.rightBarButtonItem=[[UIBarButtonItem alloc]initWithTitle:@"Trackpad" style:UIBarButtonItemStylePlain target:self action:@selector(pad)];
}
-(void)pad {[(ABTabs *)self.tabBarController togglePad];}
-(void)viewWillAppear:(BOOL)animated {
    [super viewWillAppear:animated];
    UIDevice.currentDevice.batteryMonitoringEnabled=YES;
    self.tableView.backgroundColor=background();
    [self.tableView reloadData];
    [_tick invalidate];
    _tick=[NSTimer scheduledTimerWithTimeInterval:30 target:self selector:@selector(refresh:) userInfo:nil repeats:YES];
}
-(void)refresh:(NSTimer *)t {if(self.view.window)[self.tableView reloadData];}
-(void)viewDidDisappear:(BOOL)a {[super viewDidDisappear:a];[_tick invalidate];_tick=nil;UIDevice.currentDevice.batteryMonitoringEnabled=NO;}
-(NSInteger)numberOfSectionsInTableView:(UITableView *)t{return 3;}
-(NSInteger)tableView:(UITableView *)t numberOfRowsInSection:(NSInteger)s{return s==0?1:s==1?2:3;}
-(NSString *)tableView:(UITableView *)t titleForHeaderInSection:(NSInteger)s{return @[@"At a glance",@"AirDeck preferences",@"Workspace"][s];}
-(UITableViewCell *)tableView:(UITableView *)t cellForRowAtIndexPath:(NSIndexPath *)p {
    UITableViewCell *c=[[UITableViewCell alloc]initWithStyle:UITableViewCellStyleSubtitle reuseIdentifier:nil];
    c.backgroundColor=card(); c.textLabel.textColor=ink();c.detailTextLabel.textColor=accent();c.detailTextLabel.numberOfLines=0;
    if(!p.section){
        c.textLabel.text=[NSDateFormatter localizedStringFromDate:NSDate.date dateStyle:NSDateFormatterFullStyle timeStyle:NSDateFormatterShortStyle];
        float n=UIDevice.currentDevice.batteryLevel;
        c.detailTextLabel.text=n<0?@"Battery unavailable":[NSString stringWithFormat:@"Battery  %.0f%%",n*100];
    }else if(p.section==1){
        c.textLabel.text=@[@"Dark appearance",@"Reduce transitions"][p.row];
        UISwitch *s=[UISwitch new];s.tag=p.row;s.on=[prefs() boolForKey:p.row?@"Reduce":@"Night"];
        [s addTarget:self action:@selector(change:) forControlEvents:UIControlEventValueChanged];c.accessoryView=s;
    }else{
        c.textLabel.text=@[@"Slide over a webpage",@"View a Mac using a VNC app",@"Time an AirDeck launch"][p.row];
        c.detailTextLabel.text=@[@"Open a second browser sheet inside this app.",@"Requires a separate VNC client and Mac Screen Sharing.",[NSString stringWithFormat:@"Last start to first screen • %@",[prefs() stringForKey:@"Launch"]?:@"Measuring"]][p.row];
    }
    return c;
}
-(void)change:(UISwitch *)s {
    [prefs() setBool:s.on forKey:s.tag?@"Reduce":@"Night"];
    if(!s.tag){[(ABTabs *)self.tabBarController apply];self.tableView.backgroundColor=background();[self.tableView reloadData];}
}
-(void)tableView:(UITableView *)t didSelectRowAtIndexPath:(NSIndexPath *)p {
    [t deselectRowAtIndexPath:p animated:YES]; if(p.section!=2)return;
    if(p.row==0){
        UINavigationController *n=[[UINavigationController alloc]initWithRootViewController:[ABWeb new]];
        n.modalPresentationStyle=UIModalPresentationFormSheet;
        [self presentViewController:n animated:![prefs() boolForKey:@"Reduce"] completion:nil];
    }else if(p.row==1){
        UIAlertController *a=[UIAlertController alertControllerWithTitle:@"Mac screen" message:@"Enter a trusted Mac host name or IPv4 address. Your VNC app handles the connection." preferredStyle:UIAlertControllerStyleAlert];
        [a addTextFieldWithConfigurationHandler:^(UITextField *f){f.placeholder=@"mac.local";f.autocapitalizationType=UITextAutocapitalizationTypeNone;}];
        [a addAction:[UIAlertAction actionWithTitle:@"Cancel" style:UIAlertActionStyleCancel handler:nil]];
        __weak UIAlertController *weak=a;
        [a addAction:[UIAlertAction actionWithTitle:@"Open client" style:UIAlertActionStyleDefault handler:^(UIAlertAction *action){
            NSString *h=weak.textFields.firstObject.text;
            if(!h.length||h.length>253||[h rangeOfCharacterFromSet:[[NSCharacterSet characterSetWithCharactersInString:@"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-"] invertedSet]].location!=NSNotFound){
                alert(self,@"Check host",@"Use a host name without credentials or a port.");return;
            }
            NSURL *url=[NSURL URLWithString:[@"vnc://" stringByAppendingString:h]];
            if (!url.host.length) return;
            [UIApplication.sharedApplication openURL:url options:@{} completionHandler:^(BOOL ok){
                if(!ok)alert(self,@"No VNC client",@"Use an installed client that accepts vnc links.");
            }];
        }]];
        [self presentViewController:a animated:YES completion:nil];
    }else alert(self,@"Launch timing",@"Measures main() to the first visible AirDeck screen, excluding earlier system work. Quit and reopen for a new sample.");
}
@end

static CFTimeInterval start;
@interface ABDelegate : UIResponder <UIApplicationDelegate>
@property(nonatomic,strong) UIWindow *window;
@end
@implementation ABDelegate
-(BOOL)application:(UIApplication *)app didFinishLaunchingWithOptions:(NSDictionary *)o {
    [prefs() registerDefaults:@{@"Night":@YES}];
    self.window=[[UIWindow alloc]initWithFrame:UIScreen.mainScreen.bounds];
    self.window.rootViewController=[ABTabs new];
    [self.window makeKeyAndVisible];return YES;
}
-(void)applicationDidBecomeActive:(UIApplication *)app {
    if(start){[prefs() setObject:[NSString stringWithFormat:@"%.0f ms",(CACurrentMediaTime()-start)*1000] forKey:@"Launch"];start=0;}
}
@end
int main(int argc,char **argv){@autoreleasepool{start=CACurrentMediaTime();return UIApplicationMain(argc,argv,nil,NSStringFromClass(ABDelegate.class));}}
