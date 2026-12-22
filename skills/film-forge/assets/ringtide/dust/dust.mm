// RINGTIDE / a six-second orbital dust shot. Usage: see render.sh.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <array>
#include <chrono>
using namespace std;
using Texture=id<MTLTexture>;
using Pipeline=id<MTLComputePipelineState>;
using Device=id<MTLDevice>;

static void check(id o, NSError *err=nil) {
    if (!o) { fprintf(stderr, "%s\n", err ? err.localizedDescription.UTF8String : "Metal resource unavailable"); exit(1); }
}
static Texture tex(Device dev, MTLPixelFormat format, int w, int h) {
    auto d = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:format width:w height:h mipmapped:NO];
    d.usage = MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead | MTLTextureUsageShaderWrite;
    d.storageMode = MTLStorageModePrivate;
    auto t = [dev newTextureWithDescriptor:d];
    check(t);
    return t;
}
struct Uniforms {
    float time, scale, density, shutter;
    uint32_t width,height, n, samples;
};

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        if (argc < 7) {fprintf(stderr,"usage: dust width frame_start frame_stop increment particles samples\n");return 2;}
        const int width=atoi(argv[1]), height=width*16/9, start=atoi(argv[2]), stop=atoi(argv[3]), inc=atoi(argv[4]), n=atoi(argv[5]), samples=atoi(argv[6]);
        if(width % 18 || width<18 || inc<1 || n<1 || samples<1 || stop<=start) return 2;
        Device d=MTLCreateSystemDefaultDevice(); check(d);
        auto queue=[d newCommandQueue];
        NSError *err=nil;
        NSString *src=[NSString stringWithContentsOfFile:@"dust.metal" encoding:NSUTF8StringEncoding error:&err];check(src,err);
        auto lib=[d newLibraryWithSource:src options:nil error:&err];check(lib,err);
        if(err) fprintf(stderr, "%s\n", err.localizedDescription.UTF8String);
        auto make = [&](NSString *name){
            auto f=[lib newFunctionWithName:name];check(f);
            NSError *e=nil;
            auto p=[d newComputePipelineStateWithFunction:f error:&e];check(p,e);return p;
        };
        auto state=[MTLRenderPipelineDescriptor new];
        state.vertexFunction=[lib newFunctionWithName:@"spin"];
        state.fragmentFunction=[lib newFunctionWithName:@"expose"];
        auto a=state.colorAttachments[0];
        a.pixelFormat=MTLPixelFormatRGBA16Float;
        a.blendingEnabled=YES;
        a.sourceRGBBlendFactor=MTLBlendFactorOne;
        a.destinationRGBBlendFactor=MTLBlendFactorOne;
        a.rgbBlendOperation=MTLBlendOperationAdd;
        auto raster=[d newRenderPipelineStateWithDescriptor:state error:&err]; check(raster,err);
        auto down=make(@"reduceGlow");
        auto up=make(@"scatter");
        auto finish=make(@"finish");
        constexpr int levels=7;
        array<Texture,levels> glow;
        array<Texture,levels-1> halo;
        for(int i=0;i<levels;i++) glow[i]=tex(d,MTLPixelFormatRGBA16Float,max(1,width>>i),max(1,height>>i));
        for(int i=1;i<levels-1;i++) halo[i]=tex(d,MTLPixelFormatRGBA16Float,max(1,width>>i),max(1,height>>i));
        auto bytes=width*height*4;
        auto out=[d newBufferWithLength:bytes options:MTLResourceStorageModeShared];check(out);
        auto t0=chrono::steady_clock::now();
        for(int frame=start; frame<stop;frame+=inc) @autoreleasepool {
            auto cmd=[queue commandBuffer];
            Uniforms u = { frame/30.f, width/1080.f, 1800000.f/n, 0.52f/30, (uint32_t)width,(uint32_t)height, (uint32_t)n, (uint32_t)samples };
            auto rp=[MTLRenderPassDescriptor renderPassDescriptor];
            rp.colorAttachments[0].texture=glow[0];
            rp.colorAttachments[0].loadAction=MTLLoadActionClear;
            rp.colorAttachments[0].storeAction=MTLStoreActionStore;
            rp.colorAttachments[0].clearColor=MTLClearColorMake(0,0,0,0);
            auto enc=[cmd renderCommandEncoderWithDescriptor:rp];
            [enc setRenderPipelineState:raster];
            [enc setVertexBytes:&u length:sizeof(u) atIndex:0];
            [enc drawPrimitives:MTLPrimitiveTypePoint vertexStart:0 vertexCount:n instanceCount:samples];
            [enc endEncoding];

            auto stage=[&](Pipeline pipe,Texture fine,Texture coarse,Texture target,int lod) {
                auto e=[cmd computeCommandEncoder];
                [e setComputePipelineState:pipe];
                [e setTexture:fine atIndex:0];
                if(coarse) [e setTexture:coarse atIndex:1];
                if(target) [e setTexture:target atIndex:2];
                [e setBytes:&u length:sizeof(u) atIndex:0];
                [e setBytes:&lod length:sizeof(lod) atIndex:1];
                [e setBuffer:out offset:0 atIndex:2];
                auto size = target ? target : fine;
                [e dispatchThreads:MTLSizeMake(size.width,size.height,1) threadsPerThreadgroup:MTLSizeMake(16,16,1)];
                [e endEncoding];
            };
            for(int i=1;i<levels;i++) stage(down,glow[i-1],nil,glow[i],i);
            for(int i=levels-2;i>0;i--) stage(up,glow[i],i==levels-2? glow.back():halo[i+1],halo[i],i);
            stage(finish,glow[0],halo[1],nil,0);
            [cmd commit];
            [cmd waitUntilCompleted];
            if(cmd.error) check(nil,cmd.error);
            if(fwrite(out.contents,1,bytes,stdout)!=(size_t)bytes) return 2;
            auto t=chrono::steady_clock::now();
            if(inc>1 || (frame-start)%10==0 || frame==stop-1) {
                fprintf(stderr,"frame %03d | GPU %.1fms | elapsed %.1fs\n",frame,(cmd.GPUEndTime-cmd.GPUStartTime)*1000,chrono::duration<double>(t-t0).count());
            }
        }
    }
    return 0;
}
