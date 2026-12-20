#import "Graphics.h"
#import "Port.h"
#import <sys/utsname.h>
#import <TargetConditionals.h>

static UIColor *color(unsigned c) {
    return [UIColor colorWithRed:(c>>16)/255. green:((c>>8)&255)/255. blue:(c&255)/255. alpha:1];
}
static UILabel *label(NSString *s, CGFloat size, unsigned tint, CGFloat weight){
    UILabel *v=[UILabel new];v.numberOfLines=0;v.text=s;v.textColor=color(tint);
    v.font=[UIFont systemFontOfSize:size weight:weight];return v;
}
static NSString *machine(void){
    struct utsname m={0};uname(&m);
    return [NSString stringWithUTF8String:m.machine];
}
static NSURL *reportPath(void) {
    return [[NSFileManager.defaultManager URLsForDirectory:NSDocumentDirectory inDomains:NSUserDomainMask].firstObject URLByAppendingPathComponent:@"AirBridge-results.json"];
}
static NSString *decode(NSString *s) {
    NSMutableString *out=[NSMutableString string];
    NSUInteger i=0;
    while(i<s.length){
        if([s characterAtIndex:i]=='&'){
            NSRange r=[s rangeOfString:@";" options:0 range:NSMakeRange(i,MIN(65,s.length-i))];
            if(r.location!=NSNotFound){
                NSString *name=[s substringWithRange:NSMakeRange(i+1,r.location-i)];
                NSData *data=[name dataUsingEncoding:NSASCIIStringEncoding];
                uint32_t pair[2]={0};
                int n=ab13_entity(data.bytes,data.length,pair);
                if(n){
                    NSString *entity=[[NSString alloc]initWithBytes:pair length:n*4 encoding:NSUTF32LittleEndianStringEncoding];
                    if(entity){[out appendString:entity];i=NSMaxRange(r);continue;}
                }
            }
        }
        NSRange chunk=[s rangeOfComposedCharacterSequenceAtIndex:i];
        [out appendString:[s substringWithRange:chunk]];i=NSMaxRange(chunk);
    }
    return out;
}
static NSString *roundTrip(NSString *input, unsigned codec){
    NSData *inData=[input dataUsingEncoding:NSUTF8StringEncoding];
    if(!inData.length||inData.length>8192)return nil;
    NSMutableData *tmp=[NSMutableData dataWithLength:32768],*utf=[NSMutableData dataWithLength:32768];
    size_t a=0,b=0;
    if(ab13_convert(codec,0,inData.bytes,inData.length,tmp.mutableBytes,tmp.length,&a) ||
       ab13_convert(codec,1,tmp.bytes,a,utf.mutableBytes,utf.length,&b))return nil;
    return [[NSString alloc]initWithBytes:utf.bytes length:b encoding:NSUTF8StringEncoding];
}
@interface BridgeController:UIViewController
@property(nonatomic,strong) UIScrollView *scroll;
@property(nonatomic,strong) UIStackView *stack;
@property(nonatomic,strong) UIImageView *scene;
@property(nonatomic,strong) UILabel *status,*web,*codec,*gpu,*decoded;
@property(nonatomic,strong) UIButton *run,*share;
@property(nonatomic,strong) UITextField *input;
@property(nonatomic,strong) UISegmentedControl *charset;
@property(nonatomic,assign) BOOL started;
@end
@implementation BridgeController
-(UIButton *)action:(NSString *)title selector:(SEL)sel primary:(BOOL)primary {
    UIButton *b=[UIButton buttonWithType:UIButtonTypeSystem];
    [b setTitle:title forState:UIControlStateNormal];
    [b setTitleColor:color(primary?0x082330:0xd8eeff) forState:UIControlStateNormal];
    b.backgroundColor=color(primary?0x67e3ca:0x263650);b.layer.cornerRadius=11;
    b.titleLabel.font=[UIFont systemFontOfSize:16 weight:UIFontWeightSemibold];
    [b addTarget:self action:sel forControlEvents:UIControlEventTouchUpInside];return b;
}
-(void)add:(UIView *)view height:(CGFloat)height {
    [_stack addArrangedSubview:view];
    if(height)[view.heightAnchor constraintEqualToConstant:height].active=YES;
}
-(void)viewDidLoad{
    [super viewDidLoad];
    self.view.backgroundColor=color(0x0b1425);
    _scroll=[UIScrollView new];_scroll.keyboardDismissMode=UIScrollViewKeyboardDismissModeOnDrag;
    [self.view addSubview:_scroll];
    _stack=[UIStackView new];_stack.axis=UILayoutConstraintAxisVertical;_stack.spacing=14;
    [_scroll addSubview:_stack];
    [self add:label(@"AIRBRIDGE    /    R18",14,0x64e5ca,UIFontWeightBold) height:0];
    [self add:label(@"iOS 13.1 components",34,0xf3f8ff,UIFontWeightBold) height:0];
    NSString *device=[NSString stringWithFormat:@"%@   •   iOS %@   •   %@",UIDevice.currentDevice.model,UIDevice.currentDevice.systemVersion,TARGET_OS_SIMULATOR?@"Simulator":machine()];
    [self add:label(device,16,0xa3b5cb,UIFontWeightRegular) height:0];
    _scene=[UIImageView new];_scene.layer.cornerRadius=16;_scene.clipsToBounds=YES;_scene.backgroundColor=color(0x153550);
    _scene.contentMode=UIViewContentModeScaleAspectFill;[self add:_scene height:148];
    _status=label(@"Checking components…",20,0xf4f8ff,UIFontWeightSemibold);[self add:_status height:0];
    _web=label(@"WebCore  •  Checking entity names",16,0xb2cbdf,UIFontWeightRegular);
    _codec=label(@"libiconv  •  Converting text",16,0xb2cbdf,UIFontWeightRegular);
    _gpu=label(@"Metal  •  Comparing pixels",16,0xb2cbdf,UIFontWeightRegular);
    for(UILabel *l in @[_web,_codec,_gpu])[self add:l height:0];
    _run=[self action:@"Run again" selector:@selector(test) primary:YES];
    _share=[self action:@"Share report" selector:@selector(send) primary:NO];
    UIStackView *buttons=[[UIStackView alloc]initWithArrangedSubviews:@[_run,_share]];
    buttons.spacing=12;buttons.distribution=UIStackViewDistributionFillEqually;[self add:buttons height:48];
    [_stack setCustomSpacing:30 afterView:buttons];
    [self add:label(@"Try the port",22,0xf3f8ff,UIFontWeightSemibold) height:0];
    [self add:label(@"Decode HTML names, then round-trip the text through a character encoding.",15,0xadc0d5,UIFontWeightRegular) height:0];
    _input=[UITextField new];_input.text=@"Caf&eacute; &amp; tea  &rarr;  مرحبا";_input.backgroundColor=color(0x182942);_input.textColor=color(0xf3f8ff);
    _input.layer.cornerRadius=10;_input.clearButtonMode=UITextFieldViewModeWhileEditing;_input.autocorrectionType=UITextAutocorrectionTypeNo;
    _input.autocapitalizationType=UITextAutocapitalizationTypeNone;_input.leftView=[[UIView alloc]initWithFrame:CGRectMake(0,0,14,20)];
    _input.leftViewMode=UITextFieldViewModeAlways;
    [_input addTarget:self action:@selector(preview) forControlEvents:UIControlEventEditingChanged];
    [_input addTarget:self action:@selector(endInput) forControlEvents:UIControlEventEditingDidEndOnExit];
    [self add:_input height:46];
    _charset=[[UISegmentedControl alloc]initWithItems:@[@"UTF-8",@"Arabic",@"Latin 1",@"SJIS",@"Big5",@"UTF-16"]];
    _charset.selectedSegmentIndex=0;_charset.tintColor=color(0x67e3ca);
    [_charset setTitleTextAttributes:@{NSForegroundColorAttributeName:color(0xe8f2fa)} forState:UIControlStateNormal];
    [_charset setTitleTextAttributes:@{NSForegroundColorAttributeName:color(0x081320)} forState:UIControlStateSelected];
    if(@available(iOS 13.0,*))_charset.selectedSegmentTintColor=color(0x67e3ca);
    [_charset addTarget:self action:@selector(preview) forControlEvents:UIControlEventValueChanged];
    [self add:_charset height:36];
    _decoded=label(@"",18,0x67e3ca,UIFontWeightMedium);[self add:_decoded height:0];
    [self add:label(@"These checks run inside this app. Your installed system and drivers stay in place. The report excludes the text you enter.",14,0x9aafc8,UIFontWeightRegular) height:0];
    _input.keyboardAppearance=UIKeyboardAppearanceDark;
    [NSNotificationCenter.defaultCenter addObserver:self selector:@selector(keyboard:) name:UIKeyboardWillChangeFrameNotification object:nil];
    [self preview];
}
-(void)keyboard:(NSNotification *)note {
    CGRect frame=[note.userInfo[UIKeyboardFrameEndUserInfoKey] CGRectValue];
    CGRect available=[self.view convertRect:frame fromView:nil];
    CGFloat inset=MAX(0,self.view.bounds.size.height-CGRectGetMinY(available));
    _scroll.contentInset=UIEdgeInsetsMake(0,0,inset,0);
    _scroll.scrollIndicatorInsets=_scroll.contentInset;
    if(inset && _input.isFirstResponder) {
        CGRect rect=[_scroll convertRect:CGRectUnion(_input.frame,_decoded.frame) fromView:_stack];
        [_scroll scrollRectToVisible:CGRectInset(rect,0,-15) animated:YES];
    }
}
-(UIStatusBarStyle)preferredStatusBarStyle{return UIStatusBarStyleLightContent;}
-(void)viewDidLayoutSubviews{
    [super viewDidLayoutSubviews];
    _scroll.frame=self.view.bounds;
    CGFloat w=MAX(300,MIN(664,_scroll.bounds.size.width-48));
    CGFloat h=[_stack systemLayoutSizeFittingSize:CGSizeMake(w,0) withHorizontalFittingPriority:UILayoutPriorityRequired verticalFittingPriority:UILayoutPriorityFittingSizeLevel].height;
    _stack.frame=CGRectMake((_scroll.bounds.size.width-w)/2,26,w,ceil(h));_scroll.contentSize=CGSizeMake(_scroll.bounds.size.width,ceil(h)+90);
}
-(void)endInput{[_input resignFirstResponder];}
-(void)preview {
    NSString *value=_input.text.length>2048?nil:decode(_input.text);
    NSString *display=value.length?roundTrip(value,(unsigned)_charset.selectedSegmentIndex):nil;
    _decoded.text=display?:(!_input.text.length?@"Enter some text.":!value?@"Please use 2,048 characters or fewer.":@"Some characters cannot be represented. Try UTF-8.");
    [self.view setNeedsLayout];
}
#if TARGET_OS_SIMULATOR
// Exercise real text-field and selector events without receiving external input.
-(BOOL)checkControls{
    NSString *previous=_input.text;
    NSInteger selected=_charset.selectedSegmentIndex;
    BOOL ok=YES;
    NSArray *vectors=@[@"Caf&eacute;",@"مرحبا",@"caf&eacute;",@"日本語",@"中文",@"iPad 🌐"];
    NSArray *expected=@[@"Café",@"مرحبا",@"café",@"日本語",@"中文",@"iPad 🌐"];
    for(NSUInteger k=0;k<vectors.count;k++){
        _input.text=vectors[k];[_input sendActionsForControlEvents:UIControlEventEditingChanged];
        _charset.selectedSegmentIndex=k;[_charset sendActionsForControlEvents:UIControlEventValueChanged];
        ok=ok&&[_decoded.text isEqual:expected[k]];
    }
    _charset.selectedSegmentIndex=2;[_charset sendActionsForControlEvents:UIControlEventValueChanged];
    ok=ok&&[_decoded.text hasPrefix:@"Some characters"];
    _input.text=@"";[_input sendActionsForControlEvents:UIControlEventEditingChanged];
    ok=ok&&[_decoded.text isEqual:@"Enter some text."];
    _input.text=previous;_charset.selectedSegmentIndex=selected;[self preview];
    return ok;
}
#endif
-(void)viewDidAppear:(BOOL)animated{
    [super viewDidAppear:animated];if(!_started){_started=YES;[self test];}
}
-(void)send{
    UIActivityViewController *share=[[UIActivityViewController alloc]initWithActivityItems:@[reportPath()] applicationActivities:nil];
    share.popoverPresentationController.sourceView=_share;share.popoverPresentationController.sourceRect=_share.bounds;
    [self presentViewController:share animated:YES completion:nil];
}
-(void)test{
    if(!_run.enabled)return;
    NSString *controls=@"manual";
#if TARGET_OS_SIMULATOR
    controls=[self checkControls]?@"pass":@"fail";
#endif
    _run.enabled=NO;_share.enabled=NO;_status.text=@"Checking components…";
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),^{
        @autoreleasepool{
            unsigned names=ab13_verify_table(),codecs=ab13_verify_codecs();
            BOOL integrated=[roundTrip(decode(@"&lt;مرحبا&gt; &amp; caf&eacute;"),0) isEqualToString:@"<مرحبا> & café"] &&
                [decode(@"&NotEqualTilde;") isEqualToString:@"\u2242\u0338"] && [decode(@"&xyz123;") isEqualToString:@"&xyz123;"];
            UIImage *image=nil;NSDictionary *graphics=ABRender(&image);
            dispatch_async(dispatch_get_main_queue(),^{
                BOOL ok=names==2231&&codecs==6&&integrated;
                BOOL metal=[graphics[@"status"] isEqual:@"pass"];
                self.scene.image=image;
                self.status.text=ok?(metal?@"Text and graphics checks passed":@"Text passed · Metal needs review"):@"Text checks failed";
                self.web.text=[NSString stringWithFormat:@"WebCore    %u / 2,231 entity names",names];
                self.codec.text=[NSString stringWithFormat:@"libiconv       %u / 6 encodings   ·   Combined check %@",codecs,integrated?@"passed":@"failed"];
                self.gpu.text=metal?@"Metal           73,728 pixels matched the CPU reference":[NSString stringWithFormat:@"Metal           %@   ·   Showing the CPU reference",graphics[@"status"]];
                NSDictionary *result=@{@"project":@"AirBridge R18",@"source_release":@"13.1",@"os":UIDevice.currentDevice.systemVersion,
                    @"machine":machine(),@"simulator":@(TARGET_OS_SIMULATOR),@"boot_tested":@NO,@"host_drivers":@YES,
                    @"webcore_names":@(names),@"codec_round_trips":@(codecs),@"integration":@(integrated),@"metal":graphics,
                    @"controls":controls,@"text_pass":@(ok),@"ui_ready":@(self.view.window!=nil)};
                NSData *json=[NSJSONSerialization dataWithJSONObject:result options:NSJSONWritingPrettyPrinted error:nil];
                self.share.enabled=[json writeToURL:reportPath() atomically:YES];
                self.run.enabled=YES;[self.view setNeedsLayout];
            });
        }
    });
}
@end
@interface BridgeDelegate:UIResponder<UIApplicationDelegate>
@property(nonatomic,strong) UIWindow *window;
@end
@implementation BridgeDelegate
-(BOOL)application:(UIApplication *)app didFinishLaunchingWithOptions:(NSDictionary *)args{
    self.window=[[UIWindow alloc]initWithFrame:UIScreen.mainScreen.bounds];self.window.rootViewController=[BridgeController new];
    [self.window makeKeyAndVisible];return YES;
}
@end
int main(int argc,char **argv){@autoreleasepool{return UIApplicationMain(argc,argv,nil,NSStringFromClass(BridgeDelegate.class));}}
