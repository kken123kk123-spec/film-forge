// Headless Metal renderer. The environment is static across the take.
// Usage: ./engine coast.metal width height firstFrame frameCount fps samples [exposure]
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

struct Frame {
    int w, h, index, samples;
    float t, dt, exposure;
};
struct Wave {
    float x, z, k, amp, phase, omega, drag, pad;
};
static void die(NSString *s) {
    fprintf(stderr, "%s\n", s.UTF8String);
    exit(1);
}

int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc < 8) {
            fprintf(stderr, "usage: ./engine coast.metal width height first count fps samples [exposure]\n");
            return 1;
        }
        int w = atoi(argv[2]), h = atoi(argv[3]), start = atoi(argv[4]), count = atoi(argv[5]),
            fps = atoi(argv[6]), samples = atoi(argv[7]);
        if (w <= 0 || h <= 0 || fps <= 0 || count < 1 || w > 8192 || h > 8192 || samples < 1 || samples > 64)
            return 1;
        NSError *err = nil;
        id<MTLDevice> dev = MTLCreateSystemDefaultDevice();
        if (!dev)
            die(@"Metal GPU unavailable");
        id<MTLCommandQueue> queue = [dev newCommandQueue];
        NSString *src = [NSString stringWithContentsOfFile:@(argv[1])
                                                  encoding:NSUTF8StringEncoding
                                                     error:&err];
        if (!src)
            die(err.localizedDescription);
        id<MTLLibrary> lib = [dev newLibraryWithSource:src options:nil error:&err];
        if (!lib)
            die(err.localizedDescription);
        auto kernel = [&](NSString *name) {
            NSError *error = nil;
            auto obj = [dev newComputePipelineStateWithFunction:[lib newFunctionWithName:name] error:&error];
            if (!obj)
                die(error.localizedDescription);
            return obj;
        };
        auto sky = kernel(@"buildSky"), render = kernel(@"draw"), finish = kernel(@"finish");
        auto texture = [&](int x, int y) {
            auto td = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA16Float
                                                                         width:x
                                                                        height:y
                                                                     mipmapped:YES];
            td.usage = MTLTextureUsageShaderWrite | MTLTextureUsageShaderRead;
            td.storageMode = MTLStorageModePrivate;
            return [dev newTextureWithDescriptor:td];
        };
        auto hdr = texture(w, h), env = texture(2560, 1280);
        auto nd = [MTLTextureDescriptor new];
        nd.textureType = MTLTextureType3D;
        nd.pixelFormat = MTLPixelFormatR16Unorm;
        nd.width = nd.height = nd.depth = 128;
        nd.usage = MTLTextureUsageShaderRead;
        nd.storageMode = MTLStorageModeShared;
        auto noise = [dev newTextureWithDescriptor:nd];
        std::vector<uint16_t> cells(128 * 128 * 128);
        uint32_t seed = 78549;
        for (auto &k : cells) {
            seed ^= seed << 13;
            seed ^= seed >> 17;
            seed ^= seed << 5;
            k = seed >> 16;
        }
        [noise replaceRegion:MTLRegionMake3D(0, 0, 0, 128, 128, 128)
                 mipmapLevel:0
                       slice:0
                   withBytes:cells.data()
                 bytesPerRow:256
               bytesPerImage:32768];
        auto out = [dev newBufferWithLength:w * h * 4 options:MTLResourceStorageModeShared];
        auto t0 = std::chrono::steady_clock::now();
        // Bake the cloud lighting once. The seascape samples this map at different roughness levels.
        {
            auto cmd = [queue commandBuffer];
            auto ce = [cmd computeCommandEncoder];
            [ce setComputePipelineState:sky];
            [ce setTexture:env atIndex:0];
            [ce setTexture:noise atIndex:1];
            [ce dispatchThreads:MTLSizeMake(env.width, env.height, 1)
                threadsPerThreadgroup:MTLSizeMake(8, 8, 1)];
            [ce endEncoding];
            auto blit = [cmd blitCommandEncoder];
            [blit generateMipmapsForTexture:env];
            [blit endEncoding];
            [cmd commit];
            [cmd waitUntilCompleted];
            if (cmd.error)
                die(cmd.error.localizedDescription);
            fprintf(stderr, "sky bake %.2f s\n", cmd.GPUEndTime - cmd.GPUStartTime);
        }
        // Wind-driven swell down to centimetre-scale capillary waves.
        // The fixed seed and logarithmic frequency spacing keep the shot repeatable.
        Wave waves[72];
        std::mt19937 random(873433);
        auto uniform = [&]() { return float(random() >> 8) * (1.0f / 16777216.f); };
        for (int j = 0; j < 72; ++j) {
            float a = (uniform() + uniform() - 1.f) * 1.46f + .24f;
            if (j % 7 == 3)
                a -= 1.03f;
            if (j % 11 == 4)
                a += 1.36f;
            float k = .39f * powf(1.101f, j + .65f * uniform());
            float amplitude = (.048f + .038f * uniform()) / (k * powf(1.f + k * .66f, .179f));
            waves[j] = {sinf(a),
                        cosf(a),
                        k,
                        amplitude,
                        6.2831853f * uniform(),
                        sqrtf(k * (9.81f + .000074f * k * k)),
                        .8f * amplitude,
                        0};
        }
        for (int i = start; i < start + count; ++i) {
            @autoreleasepool {
                Frame f = {
                    w, h, i, samples, (float)i / fps, 1.f / fps, argc > 8 ? (float)atof(argv[8]) : 1.f};
                auto cmd = [queue commandBuffer];
                auto dispatch = [&](id<MTLComputePipelineState> kernel, bool first) {
                    auto ce = [cmd computeCommandEncoder];
                    [ce setComputePipelineState:kernel];
                    [ce setBytes:&f length:sizeof(f) atIndex:0];
                    [ce setTexture:hdr atIndex:0];
                    if (first) {
                        [ce setTexture:env atIndex:1];
                        [ce setBytes:waves length:sizeof(waves) atIndex:1];
                    } else {
                        [ce setBuffer:out offset:0 atIndex:1];
                    }
                    [ce dispatchThreads:MTLSizeMake(w, h, 1) threadsPerThreadgroup:MTLSizeMake(8, 8, 1)];
                    [ce endEncoding];
                };
                dispatch(render, true);
                auto blit = [cmd blitCommandEncoder];
                [blit generateMipmapsForTexture:hdr];
                [blit endEncoding];
                dispatch(finish, false);
                [cmd commit];
                [cmd waitUntilCompleted];
                if (cmd.error)
                    die(cmd.error.localizedDescription);
                if (fwrite(out.contents, 1, w * h * 4, stdout) != (size_t)w * h * 4)
                    return 1;
                if (i == start || i % 30 == 0 || i == start + count - 1)
                    fprintf(stderr, "frame %d  gpu %.1f ms   elapsed %.1fs\n", i,
                            (cmd.GPUEndTime - cmd.GPUStartTime) * 1000,
                            std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count());
            }
        }
    }
}
