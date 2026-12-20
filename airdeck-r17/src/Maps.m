#import "AB.h"
#import <MapKit/MapKit.h>
@interface ABPin:MKPointAnnotation
@property(nonatomic,strong) MKMapItem *place;
@end
@implementation ABPin
@end
@interface ABMaps () <MKMapViewDelegate,UISearchBarDelegate>
@property(nonatomic,strong) MKMapView *map;
@property(nonatomic,strong) MKLocalSearch *query;
@property(nonatomic,strong) UISearchBar *search;
@end
@implementation ABMaps
-(void)viewDidLoad {
    [super viewDidLoad];
    _map=[[MKMapView alloc]initWithFrame:self.view.bounds];
    _map.autoresizingMask=UIViewAutoresizingFlexibleWidth|UIViewAutoresizingFlexibleHeight;
    _map.delegate=self;[self.view addSubview:_map];
    _search=[UISearchBar new];_search.placeholder=@"Search a city or place";_search.delegate=self;
    self.navigationItem.titleView=_search;
    self.navigationItem.rightBarButtonItem=[[UIBarButtonItem alloc]initWithTitle:@"Layers" style:UIBarButtonItemStylePlain target:self action:@selector(layers)];
    NSString *q=[prefs() stringForKey:@"SavedPlace"];
    if(q.length){_search.text=q;[self searchBarSearchButtonClicked:_search];}
    self.navigationItem.leftBarButtonItem=[[UIBarButtonItem alloc]initWithTitle:@"Remember" style:UIBarButtonItemStylePlain target:self action:@selector(save)];
}
-(void)save {
    if(_search.text.length)[prefs() setObject:_search.text forKey:@"SavedPlace"];
    else [prefs() removeObjectForKey:@"SavedPlace"];
    alert(self,@"Map start",_search.text.length?@"This search will run when you next open this tab after launch. Clear the field and tap Remember to forget it.":@"Search forgotten.");
}
-(void)layers {_map.mapType=_map.mapType==MKMapTypeStandard?MKMapTypeHybrid:MKMapTypeStandard;}
-(void)searchBarSearchButtonClicked:(UISearchBar *)s {
    [s resignFirstResponder];[_query cancel];if(!s.text.length)return;
    MKLocalSearchRequest *r=[MKLocalSearchRequest new];r.naturalLanguageQuery=s.text;
    MKLocalSearch *q=[[MKLocalSearch alloc]initWithRequest:r];_query=q;
    __weak ABMaps *weak=self;
    [q startWithCompletionHandler:^(MKLocalSearchResponse *result,NSError *e){
        ABMaps *owner=weak;if(!owner||owner.query!=q)return;
        owner.query=nil;
        if(!result.mapItems.count){if(owner.view.window)alert(owner,@"No map result",e.localizedDescription?:@"Try a more specific location.");return;}
        MKMapView *m=owner.map;[m removeAnnotations:m.annotations];
        for(MKMapItem *item in result.mapItems){
            ABPin *p=[ABPin new];p.coordinate=item.placemark.coordinate;p.title=item.name?:@"Place";p.subtitle=item.placemark.locality;p.place=item;[m addAnnotation:p];
        }
        [m showAnnotations:m.annotations animated:![prefs() boolForKey:@"Reduce"]];
    }];
}
-(MKAnnotationView *)mapView:(MKMapView *)m viewForAnnotation:(id<MKAnnotation>)a {
    if(![a isKindOfClass:ABPin.class])return nil;
    MKMarkerAnnotationView *v=(id)[m dequeueReusableAnnotationViewWithIdentifier:@"pin"];
    if(!v)v=[[MKMarkerAnnotationView alloc]initWithAnnotation:a reuseIdentifier:@"pin"];
    v.annotation=a;v.canShowCallout=YES;v.rightCalloutAccessoryView=[UIButton buttonWithType:UIButtonTypeDetailDisclosure];return v;
}
-(void)mapView:(MKMapView *)m annotationView:(MKAnnotationView *)v calloutAccessoryControlTapped:(UIControl *)c {
    if([v.annotation isKindOfClass:ABPin.class])[((ABPin *)v.annotation).place openInMapsWithLaunchOptions:nil];
}
@end
