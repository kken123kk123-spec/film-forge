// A headless macOS renderer. Metal evaluates each camera exposure in HDR,
// then maps it to packed RGBA8 on stdout for the encoder in render.sh.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <vector>

struct Frame {
    int w, h, index, samples;
    float t, dt, exposure;
};

static void die(NSString *s) {
    fprintf(stderr, "%s\n", s.UTF8String);
    exit(1);
}

int main(int argc, char **argv) {
  @autoreleasepool {
    if (argc < 8) {
        fprintf(stderr, "Usage: ./engine shader.metal width height first count fps samples [exposure]\n");
        return 1;
    }
    int w=atoi(argv[2]), h=atoi(argv[3]), start=atoi(argv[4]);
    int count=atoi(argv[5]), fps=atoi(argv[6]), samples=atoi(argv[7]);
    float exposure=argc>8 ? (float)atof(argv[8]) : 1.f;
    if (samples<1 || w<=0 || h<=0 || fps<=0 || count<1 || w>8192 || h>8192) return 1;

    NSError *err=nil;
    id<MTLDevice> device=MTLCreateSystemDefaultDevice();
    if (!device) die(@"Metal GPU unavailable");
    auto queue=[device newCommandQueue];
    NSString *src=[NSString stringWithContentsOfFile:@(argv[1])
                                             encoding:NSUTF8StringEncoding error:&err];
    if (!src) die(err.localizedDescription);
    auto lib=[device newLibraryWithSource:src options:nil error:&err];
    if (!lib) die(err.localizedDescription);
    auto kernel=[&](NSString *name) {
        NSError *error=nil;
        auto fn=[lib newFunctionWithName:name];
        if (!fn) die([@"Missing shader function " stringByAppendingString:name]);
        auto obj=[device newComputePipelineStateWithFunction:fn error:&error];
        if (!obj) die(error.localizedDescription);
        return obj;
    };
    auto render=kernel(@"draw"), finish=kernel(@"finish");

    auto td=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA16Float
                                                              width:w height:h mipmapped:YES];
    td.usage=MTLTextureUsageShaderWrite|MTLTextureUsageShaderRead;
    td.storageMode=MTLStorageModePrivate;
    auto hdr=[device newTextureWithDescriptor:td];

    // Each slice provides a deterministic noise field for a feature of the terrain.
    auto nd=[MTLTextureDescriptor new];
    nd.textureType=MTLTextureType3D;
    nd.pixelFormat=MTLPixelFormatR16Unorm;
    nd.width=nd.height=nd.depth=128;
    nd.usage=MTLTextureUsageShaderRead;
    nd.storageMode=MTLStorageModeShared;
    auto noise=[device newTextureWithDescriptor:nd];
    std::vector<uint16_t> cells(128*128*128);
    uint32_t seed=78549;
    for (auto &cell : cells) {
        seed^=seed<<13;
        seed^=seed>>17;
        seed^=seed<<5;
        cell=seed>>16;
    }
    [noise replaceRegion:MTLRegionMake3D(0,0,0,128,128,128) mipmapLevel:0 slice:0
               withBytes:cells.data() bytesPerRow:256 bytesPerImage:32768];
    auto out=[device newBufferWithLength:w*h*4 options:MTLResourceStorageModeShared];
    auto t0=std::chrono::steady_clock::now();

    for (int i=start; i<start+count; ++i) {
      @autoreleasepool {
        Frame f={w,h,i,samples,(float)i/fps,1.f/fps,exposure};
        auto cmd=[queue commandBuffer];
        auto dispatch=[&](id<MTLComputePipelineState> stage, bool first) {
            auto ce=[cmd computeCommandEncoder];
            [ce setComputePipelineState:stage];
            [ce setBytes:&f length:sizeof(f) atIndex:0];
            [ce setTexture:hdr atIndex:0];
            if (first) [ce setTexture:noise atIndex:1];
            else [ce setBuffer:out offset:0 atIndex:1];
            [ce dispatchThreads:MTLSizeMake(w,h,1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];
            [ce endEncoding];
        };
        dispatch(render,true);
        auto blit=[cmd blitCommandEncoder];
        [blit generateMipmapsForTexture:hdr];
        [blit endEncoding];
        dispatch(finish,false);
        [cmd commit];
        [cmd waitUntilCompleted];
        if (cmd.error) die(cmd.error.localizedDescription);
        if (fwrite(out.contents,1,w*h*4,stdout)!=(size_t)w*h*4) return 1;
        if (i==start || i%30==0 || i==start+count-1) {
            double elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count();
            fprintf(stderr, "frame %d  gpu %.1f ms  elapsed %.1fs\n",
                    i,(cmd.GPUEndTime-cmd.GPUStartTime)*1000,elapsed);
        }
      }
    }
  }
}
