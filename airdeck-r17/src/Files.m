#import "AB.h"
#import <QuickLook/QuickLook.h>
@interface ABFiles () <UIDocumentPickerDelegate,QLPreviewControllerDataSource>
@property(nonatomic,strong) NSMutableArray<NSURL *> *urls;
@property(nonatomic,strong) NSMutableOrderedSet<NSURL *> *marked;
@property(nonatomic,assign) NSInteger previous;
@property(nonatomic,assign) BOOL adding;
@end
@implementation ABFiles
-(void)viewDidLoad {
    [super viewDidLoad];
    _marked=[NSMutableOrderedSet orderedSet];_urls=[NSMutableArray array];
    self.navigationItem.leftBarButtonItem=[[UIBarButtonItem alloc]initWithTitle:@"Browse" style:UIBarButtonItemStylePlain target:self action:@selector(browse)];
    self.navigationItem.rightBarButtonItem=[[UIBarButtonItem alloc]initWithTitle:@"Share" style:UIBarButtonItemStylePlain target:self action:@selector(share)];
    UILabel *l=[[UILabel alloc]initWithFrame:CGRectMake(0,0,self.view.bounds.size.width,95)];
    l.text=@"Browse Files and installed providers, including SMB providers.\nTap to preview. Drag with two fingers to select copies to share.";
    l.numberOfLines=0;l.textAlignment=NSTextAlignmentCenter;l.textColor=UIColor.grayColor;
    self.tableView.tableHeaderView=l;
    UIPanGestureRecognizer *g=[[UIPanGestureRecognizer alloc]initWithTarget:self action:@selector(sweep:)];
    g.minimumNumberOfTouches=2;g.maximumNumberOfTouches=2;
    self.tableView.panGestureRecognizer.maximumNumberOfTouches=1;[self.tableView addGestureRecognizer:g];
}
-(void)viewWillAppear:(BOOL)a {
    [super viewWillAppear:a];self.tableView.backgroundColor=background();
    [self.tableView reloadData];
}
-(void)browse{
    UIDocumentPickerViewController *p=[[UIDocumentPickerViewController alloc]initWithDocumentTypes:@[@"public.data",@"com.adobe.pdf"] inMode:UIDocumentPickerModeImport];
    p.allowsMultipleSelection=YES;p.delegate=self;
    [self presentViewController:p animated:YES completion:nil];
}
-(void)documentPicker:(UIDocumentPickerViewController *)p didPickDocumentsAtURLs:(NSArray<NSURL *> *)urls {
    NSFileManager *fm=NSFileManager.defaultManager;
    NSUInteger failed=0;
    for(NSURL *url in urls){
        NSNumber *size=nil,*regular=nil;
        [url getResourceValue:&size forKey:NSURLFileSizeKey error:nil];
        [url getResourceValue:&regular forKey:NSURLIsRegularFileKey error:nil];
        NSURL *dir=[[NSURL fileURLWithPath:NSTemporaryDirectory() isDirectory:YES] URLByAppendingPathComponent:NSUUID.UUID.UUIDString isDirectory:YES];
        NSURL *dest=[dir URLByAppendingPathComponent:url.lastPathComponent];
        if(!url.isFileURL||!regular.boolValue||!size||size.unsignedLongLongValue>128*1024*1024||_urls.count>=32||
           ![fm createDirectoryAtURL:dir withIntermediateDirectories:YES attributes:nil error:nil]||
           ![fm copyItemAtURL:url toURL:dest error:nil]){failed++;continue;}
        [_urls addObject:dest];
    }
    [self.tableView reloadData];
    if(failed)alert(self,@"Some files skipped",@"Up to 32 temporary copies, 128 MiB each. Check free space and provider access.");
}
-(NSInteger)tableView:(UITableView *)t numberOfRowsInSection:(NSInteger)n{return _urls.count;}
-(UITableViewCell *)tableView:(UITableView *)t cellForRowAtIndexPath:(NSIndexPath *)p {
    UITableViewCell *c=[[UITableViewCell alloc]initWithStyle:UITableViewCellStyleSubtitle reuseIdentifier:nil];
    c.textLabel.text=_urls[p.row].lastPathComponent;c.textLabel.textColor=ink();c.backgroundColor=card();
    c.detailTextLabel.text=@"Temporary copy";c.detailTextLabel.textColor=accent();
    c.accessoryType=[_marked containsObject:_urls[p.row]]?UITableViewCellAccessoryCheckmark:UITableViewCellAccessoryNone;
    return c;
}
-(void)sweep:(UIPanGestureRecognizer *)g {
    if(g.state==UIGestureRecognizerStateBegan)_previous=-1;
    if(g.state!=UIGestureRecognizerStateBegan && g.state!=UIGestureRecognizerStateChanged)return;
    NSIndexPath *p=[self.tableView indexPathForRowAtPoint:[g locationInView:self.tableView]];
    if(!p||_previous==p.row)return;
    if(_previous<0){_adding=![_marked containsObject:_urls[p.row]];_previous=p.row;}
    for(NSInteger i=MIN(_previous,p.row);i<=MAX(_previous,p.row);i++){
        if(_adding)[_marked addObject:_urls[i]];else [_marked removeObject:_urls[i]];
        [self.tableView cellForRowAtIndexPath:[NSIndexPath indexPathForRow:i inSection:0]].accessoryType=_adding?UITableViewCellAccessoryCheckmark:UITableViewCellAccessoryNone;
    }
    _previous=p.row;
}
-(void)tableView:(UITableView *)t didSelectRowAtIndexPath:(NSIndexPath *)p {
    [t deselectRowAtIndexPath:p animated:YES];
    QLPreviewController *v=[QLPreviewController new];v.dataSource=self;v.currentPreviewItemIndex=p.row;
    [self presentViewController:v animated:YES completion:nil];
}
-(NSInteger)numberOfPreviewItemsInPreviewController:(QLPreviewController *)v {return _urls.count;}
-(id<QLPreviewItem>)previewController:(QLPreviewController *)v previewItemAtIndex:(NSInteger)i{return _urls[i];}
-(void)share {
    if(!_marked.count){alert(self,@"Select copies",@"Drag with two fingers down the list first.");return;}
    shareItems(self,_marked.array,self.navigationItem.rightBarButtonItem);
}
@end
