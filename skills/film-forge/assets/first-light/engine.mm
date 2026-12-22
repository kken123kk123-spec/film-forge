// Headless Metal film renderer. Writes tightly packed RGBA8 frames to stdout.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <vector>
#include <chrono>
#include <cstdio>
#include <cstdlib>
struct Frame { int w,h,index,scene; float t,dt,quality,exposure; };
static void die(NSString *s) {fprintf(stderr,"%s\n",s.UTF8String);exit(1);}
int main(int argc,char **argv){@autoreleasepool{
 if(argc<9){fprintf(stderr,"usage: ./engine shader.metal width height first count fps scene quality [exposure]\n");return 1;}
 int w=atoi(argv[2]),h=atoi(argv[3]),start=atoi(argv[4]),count=atoi(argv[5]),fps=atoi(argv[6]),scene=atoi(argv[7]),q=atoi(argv[8]);
 if(w<=0||h<=0||fps<=0||count<1||w>8192||h>8192)return 1;
 NSError *err=nil;
 id<MTLDevice> dev=MTLCreateSystemDefaultDevice(); if(!dev)die(@"Metal GPU unavailable");
 id<MTLCommandQueue> queue=[dev newCommandQueue];
 NSString *src=[NSString stringWithContentsOfFile:@(argv[1]) encoding:NSUTF8StringEncoding error:&err];
 if(!src)die(err.localizedDescription);
 id<MTLLibrary> lib=[dev newLibraryWithSource:src options:nil error:&err];if(!lib)die(err.localizedDescription);
 auto kernel=[&](NSString *name){NSError *error=nil; auto obj=[dev newComputePipelineStateWithFunction:[lib newFunctionWithName:name] error:&error];if(!obj)die(error.localizedDescription);return obj;};
 auto render=kernel(@"draw"),finish=kernel(@"finish");
 auto td=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA16Float width:w height:h mipmapped:YES];td.usage=MTLTextureUsageShaderWrite|MTLTextureUsageShaderRead;td.storageMode=MTLStorageModePrivate;
 auto hdr=[dev newTextureWithDescriptor:td];
 auto nd=[MTLTextureDescriptor new];nd.textureType=MTLTextureType3D;nd.pixelFormat=MTLPixelFormatR16Unorm;nd.width=nd.height=nd.depth=128;nd.usage=MTLTextureUsageShaderRead;nd.storageMode=MTLStorageModeShared;
 auto noise=[dev newTextureWithDescriptor:nd];std::vector<uint16_t> cells(128*128*128);uint32_t seed=78549;
 for(auto &k:cells){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;k=seed>>16;}
 [noise replaceRegion:MTLRegionMake3D(0,0,0,128,128,128) mipmapLevel:0 slice:0 withBytes:cells.data() bytesPerRow:256 bytesPerImage:32768];
 auto mapTex=[&](int size,MTLPixelFormat fmt){
    auto d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:fmt width:size height:size mipmapped:NO];
    d.usage=MTLTextureUsageShaderWrite|MTLTextureUsageShaderRead;d.storageMode=MTLStorageModePrivate;
    return [dev newTextureWithDescriptor:d];
 };
 int S=q<1?2048:4096;
 auto rock=mapTex(S,MTLPixelFormatR32Float),pine=mapTex(S,MTLPixelFormatRGBA16Float);
 auto bake=[&](NSString *name,bool trees){
   auto cmd=[queue commandBuffer];auto c=[cmd computeCommandEncoder]; auto obj=kernel(name);
   [c setComputePipelineState:obj]; [c setTexture:noise atIndex:0]; [c setTexture:rock atIndex:1];
   if(trees)[c setTexture:pine atIndex:2];
   [c dispatchThreads:MTLSizeMake(S,S,1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];
   [c endEncoding];[cmd commit];[cmd waitUntilCompleted];
   if(cmd.error)die(cmd.error.localizedDescription);
 };
 bake(@"terrain",false); bake(@"plant",true);
 auto out=[dev newBufferWithLength:w*h*4 options:MTLResourceStorageModeShared];
 auto t0=std::chrono::steady_clock::now();
 for(int i=start;i<start+count;++i){@autoreleasepool{
  Frame f={w,h,i,scene,(float)i/fps,1.f/fps,(float)q,argc>9?(float)atof(argv[9]):1.f};
  auto cmd=[queue commandBuffer];
  auto dispatch=[&](id<MTLComputePipelineState> kernel,bool first){
   auto ce=[cmd computeCommandEncoder];[ce setComputePipelineState:kernel];[ce setBytes:&f length:sizeof(f) atIndex:0];
   [ce setTexture:hdr atIndex:0]; if(first){[ce setTexture:noise atIndex:1];[ce setTexture:rock atIndex:2];[ce setTexture:pine atIndex:3];}else{[ce setBuffer:out offset:0 atIndex:1];}
   [ce dispatchThreads:MTLSizeMake(w,h,1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];[ce endEncoding];};
  dispatch(render,true);auto blit=[cmd blitCommandEncoder];[blit generateMipmapsForTexture:hdr];[blit endEncoding];dispatch(finish,false);
  [cmd commit];[cmd waitUntilCompleted]; if(cmd.error)die(cmd.error.localizedDescription);
  if(fwrite(out.contents,1,w*h*4,stdout)!=(size_t)w*h*4)return 1;
  if(i==start||i%30==0||i==start+count-1)fprintf(stderr,"frame %d  gpu %.1f ms   elapsed %.1fs\n",i,(cmd.GPUEndTime-cmd.GPUStartTime)*1000,std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count());
 }}
}}
