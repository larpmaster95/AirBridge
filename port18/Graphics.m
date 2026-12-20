#import "Graphics.h"

enum { W=512, H=144, N=W*H };
// A deliberately integer-only image. Every pixel is checked before display.
static uint32_t pixel(unsigned x,unsigned y) {
    unsigned elevation=((x/2+19)%120);
    elevation=elevation>60?120-elevation:elevation;
    unsigned snow=(x+27)%178;
    snow=snow>89?178-snow:snow;
    const int dx=(int)x-378,dy=(int)y-43;
    unsigned c=0xff000000u|((123+y/2)<<16)|((53+y)<<8)|(19+y/3);
    if(dx*dx+dy*dy<490)c=0xff8adbff;
    if(y>31+snow/2+x/26)c=0xffa99634;
    if(y>63+elevation/2)c=0xff725822;
    if(y>94)c=0xff000000u|((190-y/3)<<16)|((224-y/2)<<8)|(20+y/4);
    if(y>99&&((x*53+y*43)%181)<11)c=0xffdfd879;
    if(y>119+((x/4+16)%32)/2)c=0xff493012;
    return c;
}
static NSString *source(void){
    return @"#include <metal_stdlib>\nusing namespace metal;\n"
    @"kernel void paint(device uint *p [[buffer(0)]],uint2 g [[thread_position_in_grid]]){"
    @"uint x=g.x,y=g.y;if(x>=512u||y>=144u)return;"
    @"uint e=(x/2u+19u)%120u;e=e>60u?120u-e:e;"
    @"uint s=(x+27u)%178u;s=s>89u?178u-s:s;"
    @"int dx=int(x)-378,dy=int(y)-43;"
    @"uint c=0xff000000u|((123u+y/2u)<<16)|((53u+y)<<8)|(19u+y/3u);"
    @"if(dx*dx+dy*dy<490)c=0xff8adbffu;"
    @"if(y>31u+s/2u+x/26u)c=0xffa99634u;"
    @"if(y>63u+e/2u)c=0xff725822u;"
    @"if(y>94u)c=0xff000000u|((190u-y/3u)<<16)|((224u-y/2u)<<8)|(20u+y/4u);"
    @"if(y>99u&&((x*53u+y*43u)%181u)<11u)c=0xffdfd879u;"
    @"if(y>119u+((x/4u+16u)%32u)/2u)c=0xff493012u;"
    @"p[y*512u+x]=c;}";
}
static UIImage *makeImage(const void *bytes) {
    NSData *copy=[NSData dataWithBytes:bytes length:4*N];
    CGDataProviderRef provider=CGDataProviderCreateWithCFData((__bridge CFDataRef)copy);
    CGColorSpaceRef space=CGColorSpaceCreateDeviceRGB();
    CGImageRef cg=CGImageCreate(W,H,8,32,4*W,space,kCGImageAlphaPremultipliedLast|kCGBitmapByteOrder32Big,provider,NULL,NO,kCGRenderingIntentDefault);
    UIImage *image=cg?[UIImage imageWithCGImage:cg]:nil;
    if(cg)CGImageRelease(cg);
    CGColorSpaceRelease(space);CGDataProviderRelease(provider);
    return image;
}
NSDictionary *ABRender(UIImage **image){
    NSMutableData *reference=[NSMutableData dataWithLength:4*N];
    uint32_t *cpu=reference.mutableBytes;
    for(unsigned y=0;y<H;y++)for(unsigned x=0;x<W;x++)cpu[y*W+x]=pixel(x,y);
    *image=makeImage(cpu);
    id<MTLDevice> gpu=MTLCreateSystemDefaultDevice();
    if(!gpu)return @{@"status":@"unavailable",@"display":@"CPU reference"};
    NSError *error=nil;
    MTLCompileOptions *options=[MTLCompileOptions new];
    options.languageVersion=MTLLanguageVersion2_0;
    id<MTLLibrary> lib=[gpu newLibraryWithSource:source() options:options error:&error];
    id<MTLFunction> fn=[lib newFunctionWithName:@"paint"];
    id<MTLComputePipelineState> ps=fn?[gpu newComputePipelineStateWithFunction:fn error:&error]:nil;
    if(!ps)return @{@"status":@"compile_error",@"reason":error.localizedDescription?:@"No pipeline"};
    id<MTLBuffer> buf=[gpu newBufferWithLength:4*N options:MTLResourceStorageModeShared];
    id<MTLCommandQueue> queue=[gpu newCommandQueue];
    id<MTLCommandBuffer> cmd=[queue commandBuffer];
    id<MTLComputeCommandEncoder> encoder=[cmd computeCommandEncoder];
    if(!buf||!encoder||ps.maxTotalThreadsPerThreadgroup<64)return @{@"status":@"resource_error"};
    [encoder setComputePipelineState:ps];[encoder setBuffer:buf offset:0 atIndex:0];
    [encoder dispatchThreadgroups:MTLSizeMake(W/8,H/8,1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];
    [encoder endEncoding];[cmd commit];[cmd waitUntilCompleted];
    if(cmd.status!=MTLCommandBufferStatusCompleted)return @{@"status":@"execution_error",@"reason":cmd.error.localizedDescription?:@"Incomplete"};
    const uint32_t *actual=buf.contents;
    unsigned mismatches=0;
    for(unsigned i=0;i<N;i++)mismatches+=actual[i]!=cpu[i];
    if(!mismatches)*image=makeImage(actual);
    return @{@"status":mismatches?@"mismatch":@"pass",@"device":gpu.name?:@"unknown",@"pixels":@(N),@"different":@(mismatches),@"display":mismatches?@"CPU reference":@"Metal output"};
}
