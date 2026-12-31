// SPDX-License-Identifier: GPL-3.0-or-later
#import <Metal/Metal.h>
#import <Foundation/Foundation.h>
#include <cassert>
#include <fstream>
#include <string>
#include <cstdint>
#include <cstdio>
int main() {@autoreleasepool{
    auto d=MTLCreateSystemDefaultDevice();
    assert(d);
    std::ifstream stream("generated.metal");
    std::string src((std::istreambuf_iterator<char>(stream)), {});
    auto idx=src.find("inline float4 bbMiniFetch(");
    auto end=src.find("\n}",idx);
    assert(idx!=std::string::npos&&end!=std::string::npos);
    auto t=std::string("#include <metal_stdlib>\nusing namespace metal;\n")+src.substr(idx,end-idx+2)+R"(
kernel void test(const device float* grid [[buffer(0)]], device uint4* checks [[buffer(1)]],uint k [[thread_position_in_grid]]) {
    uint i=((k*19411u)&65535u)*4u;
    float4 expect=float4(grid[i],grid[i + 1u],grid[i + 2u],grid[i + 3u]);
    checks[k*2] = as_type<uint4>(expect);
    checks[k*2+1] = as_type<uint4>(bbMiniFetch(grid,i));
})";
    NSError* e=nil;
    auto lib=[d newLibraryWithSource:[NSString stringWithUTF8String:t.c_str()] options:nil error:&e];
    if(!lib){NSLog(@"%@",e);return 2;}
    auto p=[d newComputePipelineStateWithFunction:[lib newFunctionWithName:@"test"] error:&e];
    assert(p);
    constexpr NSUInteger n=65536;
    auto input=[d newBufferWithLength:(n*4+8)*sizeof(uint32_t) options:MTLResourceStorageModeShared];
    auto output=[d newBufferWithLength:(n*8)*sizeof(uint32_t) options:MTLResourceStorageModeShared];
    auto a=(uint32_t*)input.contents, b=(uint32_t*)output.contents;
    uint32_t v=33;
    for (uint32_t k=0;k<n*4+8;++k){v=v*1664525u+1013904223u;a[k]=v;}
    auto q=[d newCommandQueue];
    for(unsigned z=0;z<8;z++){
        auto c=[q commandBuffer];
        auto enc=[c computeCommandEncoder];
        [enc setComputePipelineState:p]; [enc setBuffer:input offset:z*4 atIndex:0]; [enc setBuffer:output offset:0 atIndex:1];
        [enc dispatchThreads:MTLSizeMake(n,1,1) threadsPerThreadgroup:MTLSizeMake(64,1,1)];
        [enc endEncoding]; [c commit]; [c waitUntilCompleted];
        assert(c.status==MTLCommandBufferStatusCompleted);
        for(uint32_t i=0;i<n;++i)for(uint32_t j=0;j<4;++j){
            assert(b[i*8+j]==b[i*8+4+j]);
            assert(b[i*8+j]==a[4*((i*19411u)&65535u)+z+j]);
        }
    }
    printf("8 offsets, %lu components including NaNs, all identical\n",8*n*4);
}}
