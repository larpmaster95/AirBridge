#import "AB.h"
#import <WebKit/WebKit.h>

@interface ABWeb () <UITextFieldDelegate,WKNavigationDelegate,WKUIDelegate>
@property(nonatomic,strong) WKWebView *web;
@property(nonatomic,strong) UITextField *field;
@property(nonatomic,strong) UISegmentedControl *agent;
@property(nonatomic,strong) UIProgressView *line;
@end
@implementation ABWeb
-(void)viewDidLoad{
    [super viewDidLoad];
    _web=[[WKWebView alloc]initWithFrame:CGRectZero configuration:[WKWebViewConfiguration new]];
    _web.navigationDelegate=self;_web.UIDelegate=self;_web.allowsBackForwardNavigationGestures=YES;
    _field=[UITextField new];_field.delegate=self;_field.returnKeyType=UIReturnKeyGo;
    _field.autocapitalizationType=UITextAutocapitalizationTypeNone;_field.autocorrectionType=UITextAutocorrectionTypeNo;
    _field.keyboardType=UIKeyboardTypeURL;_field.placeholder=@"HTTPS address";_field.borderStyle=UITextBorderStyleRoundedRect;
    _field.clearButtonMode=UITextFieldViewModeWhileEditing;_field.backgroundColor=UIColor.whiteColor;_field.textColor=UIColor.blackColor;
    _agent=[[UISegmentedControl alloc]initWithItems:@[@"Mobile",@"Desktop"]];
    _agent.selectedSegmentIndex=[prefs() boolForKey:@"Desktop"];
    [_agent addTarget:self action:@selector(changeAgent) forControlEvents:UIControlEventValueChanged];
    [self applyAgent];self.navigationItem.titleView=_agent;
    self.navigationItem.leftBarButtonItem=[[UIBarButtonItem alloc]initWithTitle:@"Back" style:UIBarButtonItemStylePlain target:self action:@selector(back)];
    self.navigationItem.rightBarButtonItem=[[UIBarButtonItem alloc]initWithTitle:@"Open in…" style:UIBarButtonItemStylePlain target:self action:@selector(external)];
    _line=[[UIProgressView alloc]initWithProgressViewStyle:UIProgressViewStyleDefault];
    for(UIView *v in @[_field,_line,_web])[self.view addSubview:v];
}
-(void)viewWillAppear:(BOOL)b{
    [super viewWillAppear:b];self.view.backgroundColor=background();_agent.tintColor=accent();
    if(self.navigationController.presentingViewController){
        self.navigationItem.leftBarButtonItem=[[UIBarButtonItem alloc]initWithBarButtonSystemItem:UIBarButtonSystemItemDone target:self action:@selector(close)];
    }
}
-(void)viewDidLayoutSubviews{
    [super viewDidLayoutSubviews];
    CGRect r=UIEdgeInsetsInsetRect(self.view.bounds,self.view.safeAreaInsets);
    _field.frame=CGRectMake(r.origin.x+12,r.origin.y+8,r.size.width-24,37);
    _line.frame=CGRectMake(r.origin.x,r.origin.y+51,r.size.width,2);
    _web.frame=CGRectMake(r.origin.x,r.origin.y+54,r.size.width,MAX(0,r.size.height-54));
}
-(void)close{[self dismissViewControllerAnimated:YES completion:nil];}
-(void)back{if(_web.canGoBack)[_web goBack];}
-(void)applyAgent {
    _web.customUserAgent=_agent.selectedSegmentIndex?@"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_14_6) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/12.1 Safari/605.1.15":nil;
}
-(void)changeAgent{
    [prefs() setBool:_agent.selectedSegmentIndex!=0 forKey:@"Desktop"];[self applyAgent];
    if(_web.URL)[_web reload];
}
-(NSURL *)address {
    NSString *s=[_field.text stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
    if(!s.length)return nil;
    if(![s containsString:@"://"])s=[@"https://" stringByAppendingString:s];
    NSURL *u=[NSURL URLWithString:s];
    return [u.scheme.lowercaseString isEqual:@"https"] && u.host.length && !u.user && !u.password?u:nil;
}
-(BOOL)textFieldShouldReturn:(UITextField *)f {
    NSURL *u=[self address];
    if(!u){alert(self,@"Check address",@"Use HTTPS without a username or password in the address.");return NO;}
    [f resignFirstResponder];[_web loadRequest:[NSURLRequest requestWithURL:u]];return YES;
}
-(void)external{
    NSURL *u=[self address];if(!u){alert(self,@"Enter a website",@"Type an HTTPS address first.");return;}
    UIAlertController *a=[UIAlertController alertControllerWithTitle:u.host message:@"Use Safari for website sign-in. For Blinker Fluid, copy the address, switch browsers and paste it." preferredStyle:UIAlertControllerStyleActionSheet];
    a.popoverPresentationController.barButtonItem=self.navigationItem.rightBarButtonItem;
    [a addAction:[UIAlertAction actionWithTitle:@"Open in Safari" style:UIAlertActionStyleDefault handler:^(UIAlertAction *x){
        [UIApplication.sharedApplication openURL:u options:@{} completionHandler:nil];
    }]];
    [a addAction:[UIAlertAction actionWithTitle:@"Copy link for Blinker Fluid" style:UIAlertActionStyleDefault handler:^(UIAlertAction *x){
        [UIPasteboard.generalPasteboard setItems:@[@{@"public.utf8-plain-text":u.absoluteString}] options:@{UIPasteboardOptionLocalOnly:@YES,UIPasteboardOptionExpirationDate:[NSDate dateWithTimeIntervalSinceNow:90]}];
    }]];
    [a addAction:[UIAlertAction actionWithTitle:@"Cancel" style:UIAlertActionStyleCancel handler:nil]];
    [self presentViewController:a animated:YES completion:nil];
}
-(void)webView:(WKWebView *)w decidePolicyForNavigationAction:(WKNavigationAction *)a decisionHandler:(void (^)(WKNavigationActionPolicy))done {
    NSURL *u=a.request.URL;
    BOOL ok=[u.scheme.lowercaseString isEqual:@"https"] && u.host.length && !u.user && !u.password;
    done(ok?WKNavigationActionPolicyAllow:WKNavigationActionPolicyCancel);
}
-(WKWebView *)webView:(WKWebView *)w createWebViewWithConfiguration:(WKWebViewConfiguration *)c forNavigationAction:(WKNavigationAction *)a windowFeatures:(WKWindowFeatures *)f {
    if(!a.targetFrame)[w loadRequest:a.request];return nil;
}
-(void)webView:(WKWebView *)w didStartProvisionalNavigation:(WKNavigation *)n{_line.progress=.15;}
-(void)webView:(WKWebView *)w didCommitNavigation:(WKNavigation *)n{_field.text=w.URL.absoluteString;_line.progress=.55;}
-(void)webView:(WKWebView *)w didFinishNavigation:(WKNavigation *)n{_field.text=w.URL.absoluteString;_line.progress=1;}
-(void)webView:(WKWebView *)w didFailProvisionalNavigation:(WKNavigation *)n withError:(NSError *)e{
    _line.progress=0;if(e.code!=NSURLErrorCancelled)alert(self,@"Unable to load",e.localizedDescription);
}
-(void)webView:(WKWebView *)w didFailNavigation:(WKNavigation *)n withError:(NSError *)e{
    [self webView:w didFailProvisionalNavigation:n withError:e];
}
@end
