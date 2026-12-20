#import "AB.h"
#import <Photos/Photos.h>

@interface ABTile:UICollectionViewCell
@property(nonatomic,strong)UIImageView *photo;
@property(nonatomic,copy)NSString *identity;
@property(nonatomic,assign)PHImageRequestID request;
@end
@implementation ABTile
-(instancetype)initWithFrame:(CGRect)f {
    if((self=[super initWithFrame:f])){
        _photo=[[UIImageView alloc]initWithFrame:self.contentView.bounds];
        _photo.autoresizingMask=UIViewAutoresizingFlexibleWidth|UIViewAutoresizingFlexibleHeight;
        _photo.clipsToBounds=YES;_photo.contentMode=UIViewContentModeScaleAspectFill;
        [self.contentView addSubview:_photo];
        self.layer.borderColor=rgb(0x2994ff).CGColor;
    }return self;
}
-(void)prepareForReuse {
    [super prepareForReuse];
    if(_request)[PHImageManager.defaultManager cancelImageRequest:_request];
    _request=0;_identity=nil;_photo.image=nil;
}
@end

@interface ABPhotos ()<UICollectionViewDelegateFlowLayout>
@property(nonatomic,strong)PHFetchResult<PHAsset *> *photos;
@property(nonatomic,strong)NSMutableArray<NSNumber *> *indices;
@property(nonatomic,strong)NSMutableIndexSet *marked;
@property(nonatomic,strong)UISegmentedControl *group;
@property(nonatomic,strong)UIButton *empty;
@property(nonatomic,assign)NSUInteger last;
@property(nonatomic,assign)BOOL adding;
@end
@implementation ABPhotos
-(void)viewDidLoad{
    [super viewDidLoad];
    _marked=[NSMutableIndexSet indexSet];
    _group=[[UISegmentedControl alloc]initWithItems:@[@"All",@"Days",@"Months",@"Years"]];
    _group.selectedSegmentIndex=0;[_group addTarget:self action:@selector(regroup) forControlEvents:UIControlEventValueChanged];
    self.navigationItem.titleView=_group;
    self.navigationItem.leftBarButtonItem=[[UIBarButtonItem alloc]initWithTitle:@"Clear" style:UIBarButtonItemStylePlain target:self action:@selector(clear)];
    self.navigationItem.rightBarButtonItem=[[UIBarButtonItem alloc]initWithTitle:@"Share" style:UIBarButtonItemStylePlain target:self action:@selector(share)];
    [self.collectionView registerClass:ABTile.class forCellWithReuseIdentifier:@"tile"];
    _empty=[UIButton buttonWithType:UIButtonTypeSystem];[_empty addTarget:self action:@selector(ask) forControlEvents:UIControlEventTouchUpInside];
    self.collectionView.backgroundView=_empty;
    UIPanGestureRecognizer *g=[[UIPanGestureRecognizer alloc]initWithTarget:self action:@selector(sweep:)];
    g.minimumNumberOfTouches=2;g.maximumNumberOfTouches=2;
    self.collectionView.panGestureRecognizer.maximumNumberOfTouches=1;
    [self.collectionView addGestureRecognizer:g];
}
-(void)viewWillAppear:(BOOL)a {
    [super viewWillAppear:a];self.collectionView.backgroundColor=background();
    _group.tintColor=accent();[self reload];
}
-(void)ask {
    if(PHPhotoLibrary.authorizationStatus==PHAuthorizationStatusNotDetermined)
        [PHPhotoLibrary requestAuthorization:^(PHAuthorizationStatus s){dispatch_async(dispatch_get_main_queue(),^{[self reload];});}];
    else [self reload];
}
-(void)reload {
    PHAuthorizationStatus s=PHPhotoLibrary.authorizationStatus;
    _photos=nil;
    if(s==PHAuthorizationStatusAuthorized){
        PHFetchOptions *o=[PHFetchOptions new];
        o.sortDescriptors=@[[NSSortDescriptor sortDescriptorWithKey:@"creationDate" ascending:NO]];
        _photos=[PHAsset fetchAssetsWithMediaType:PHAssetMediaTypeImage options:o];
    }
    [_empty setTitle:s==PHAuthorizationStatusNotDetermined?@"Choose whether to allow Photos access":s==PHAuthorizationStatusAuthorized?@"No photos available":@"Photos access is off in Settings" forState:UIControlStateNormal];
    _empty.hidden=_photos.count>0;
    [self regroup];
}
-(void)regroup {
    _indices=[NSMutableArray array];
    NSInteger group=_group.selectedSegmentIndex;
    if(group>0){
        NSCalendar *cal=NSCalendar.currentCalendar;
        NSCalendarUnit unit=group==1?NSCalendarUnitDay:group==2?NSCalendarUnitMonth:NSCalendarUnitYear;
        NSDate *last=nil;
        for(NSUInteger i=0;i<_photos.count;i++){
            NSDate *d=_photos[i].creationDate?:NSDate.distantPast;
            if(!last||![cal isDate:d equalToDate:last toUnitGranularity:unit])[_indices addObject:@(i)];
            last=d;
        }
    }
    [self clear];[self.collectionView setContentOffset:CGPointZero animated:NO];
}
-(void)clear {[_marked removeAllIndexes];[self refreshMarks];[self.collectionView reloadData];}
-(void)refreshMarks {
    self.navigationItem.rightBarButtonItem.enabled=_marked.count>0;
    self.navigationItem.rightBarButtonItem.title=[NSString stringWithFormat:@"Share (%lu)",(unsigned long)_marked.count];
    for(NSIndexPath *p in self.collectionView.indexPathsForVisibleItems)
        [self.collectionView cellForItemAtIndexPath:p].layer.borderWidth=[_marked containsIndex:p.item]?5:0;
}
-(NSInteger)collectionView:(UICollectionView *)v numberOfItemsInSection:(NSInteger)n{return _group.selectedSegmentIndex?_indices.count:_photos.count;}
-(NSUInteger)index:(NSUInteger)i{return _group.selectedSegmentIndex?_indices[i].unsignedIntegerValue:i;}
-(CGSize)collectionView:(UICollectionView *)v layout:(UICollectionViewLayout *)l sizeForItemAtIndexPath:(NSIndexPath *)p {
    NSInteger cols=MAX(2,floor(v.bounds.size.width/137));
    CGFloat w=floor((v.bounds.size.width-(cols-1)*10)/cols);
    return CGSizeMake(w,w);
}
-(void)viewWillTransitionToSize:(CGSize)size withTransitionCoordinator:(id<UIViewControllerTransitionCoordinator>)c {
    [super viewWillTransitionToSize:size withTransitionCoordinator:c];[self.collectionView.collectionViewLayout invalidateLayout];
}
-(UICollectionViewCell *)collectionView:(UICollectionView *)v cellForItemAtIndexPath:(NSIndexPath *)p {
    ABTile *t=[v dequeueReusableCellWithReuseIdentifier:@"tile" forIndexPath:p];
    PHAsset *a=_photos[[self index:p.item]];
    t.backgroundColor=card();t.identity=a.localIdentifier;
    t.layer.borderWidth=[_marked containsIndex:p.item]?5:0;
    __weak ABTile *weak=t;
    t.request=[PHImageManager.defaultManager requestImageForAsset:a targetSize:CGSizeMake(320,320) contentMode:PHImageContentModeAspectFill options:nil resultHandler:^(UIImage *im,NSDictionary *info){
        if([weak.identity isEqualToString:a.localIdentifier])weak.photo.image=im;
    }];return t;
}
-(void)collectionView:(UICollectionView *)v didSelectItemAtIndexPath:(NSIndexPath *)p {
    if(_group.selectedSegmentIndex){
        NSUInteger idx=[self index:p.item];_group.selectedSegmentIndex=0;[self regroup];
        [v scrollToItemAtIndexPath:[NSIndexPath indexPathForItem:idx inSection:0] atScrollPosition:UICollectionViewScrollPositionCenteredVertically animated:![prefs() boolForKey:@"Reduce"]];return;
    }
    if([_marked containsIndex:p.item])[_marked removeIndex:p.item];
    else if(_marked.count<8)[_marked addIndex:p.item];else alert(self,@"Eight-photo limit",@"Share this batch first to keep memory use down.");
    [self refreshMarks];
}
-(void)sweep:(UIPanGestureRecognizer *)g {
    if(_group.selectedSegmentIndex)return;
    if(g.state==UIGestureRecognizerStateBegan)_last=NSNotFound;
    if(g.state!=UIGestureRecognizerStateBegan && g.state!=UIGestureRecognizerStateChanged)return;
    NSIndexPath *p=[self.collectionView indexPathForItemAtPoint:[g locationInView:self.collectionView]];
    if(!p||_last==p.item)return;
    if(_last==NSNotFound){_adding=![_marked containsIndex:p.item];_last=p.item;}
    for(NSUInteger i=MIN(_last,p.item);i<=MAX(_last,p.item);i++){
        if(!_adding)[_marked removeIndex:i];else if(_marked.count<8)[_marked addIndex:i];
    }
    _last=p.item;[self refreshMarks];
}
-(void)share {
    NSMutableArray *batch=[NSMutableArray array];
    [_marked enumerateIndexesUsingBlock:^(NSUInteger i,BOOL *stop){[batch addObject:self.photos[i]];}];
    self.navigationItem.rightBarButtonItem.enabled=NO;
    [self read:batch images:[NSMutableArray array]];
}
-(void)read:(NSMutableArray *)batch images:(NSMutableArray *)images {
    if(!batch.count){
        [self refreshMarks];
        if(self.view.window)shareItems(self,images,self.navigationItem.rightBarButtonItem);
        return;
    }
    PHAsset *asset=batch.lastObject;[batch removeLastObject];
    PHImageRequestOptions *options=[PHImageRequestOptions new];options.deliveryMode=PHImageRequestOptionsDeliveryModeHighQualityFormat;
    [PHImageManager.defaultManager requestImageForAsset:asset targetSize:CGSizeMake(1280,1280) contentMode:PHImageContentModeAspectFit options:options resultHandler:^(UIImage *im,NSDictionary *info){
        dispatch_async(dispatch_get_main_queue(),^{
            if(!im){[self refreshMarks];alert(self,@"Photo unavailable",@"A local image could not be read. Download the photo in Photos and retry.");return;}
            [images addObject:im];[self read:batch images:images];
        });
    }];
}
@end
