# SPDX-License-Identifier: GPL-3.0-or-later
"""Check Metal resource lookup, the guarded source rewrite and bitwise load results.
Compile only synthetic shaders. Run on macOS with Xcode, Apple Silicon and Metal.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess as sp
here=Path(__file__).resolve().parent
renderer=here.parent/"bloodborne-next/runtime/gpu/shadps4/video_core/renderer_metal"
def excerpt(source,token,end):
    data=(renderer/source).read_text()
    assert data.count(token)==1
    start=data.index(token)
    return data[start:data.index(end,start)+len(end)]
binding=excerpt("mtl_frame.h","struct BindingBank {","\n};")
logic=excerpt("mtl_shader.mm","static unsigned MiniVectorReads(std::string& src)",'return changes;\n}')
stub=r'''#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <random>
#include <string>
#include <unordered_map>
#include <vector>
using u32=uint32_t;
struct Binding { std::vector<uint64_t> elements; };
static unsigned opt;
unsigned MiniEncoderMode(){return opt;}
'''
main=r'''
static void banktest(){
    std::mt19937 gen(213);
    size_t tests=0;
    for(unsigned flags : {0,2}){
        opt=flags;
        BindingBank bank;
        std::unordered_map<u32,Binding> ref;
        auto same=[&](u32 key){
            ++tests;
            const auto* q=bank.read(key);
            const auto r=ref.find(key);
            if(r==ref.end())assert(!q||q->elements.empty());
            else assert(q&&q->elements==r->second.elements);
        };
        for(unsigned trial=0;trial<280000;++trial){
            u32 k=gen()%100;
            if(k>=35 && k<62)k+=730;
            if(k>=85 && k<100)k+=65536;
            if(trial%311==0)k=~0u;
            if(trial%509==0)k=gen();
            if(trial%107==0){
                auto saved=bank;
                bank[k].elements.assign(4,41);
                opt^=2;
                bank=std::move(saved);
                same(k);
                opt^=2;
            }
            if(gen()%3==0){
                auto n=gen()%17;
                ref[k].elements.resize(n);
                for(auto& v:ref[k].elements)v=gen();
                bank[k]=ref[k];
            }
            same(k);
        }
        for(u32 k=0;k<1010;k++)same(k);
        for(const auto& [k,_] : ref)same(k);
    }
    printf("%zu binding reads and saved states matched\n",tests);
}
int main(){
    banktest();
    std::string raw=R"(
#include <metal_stdlib>
using namespace metal;
struct _13
{
    float data[1];
};
vertex float4 probe(const device _13& ssbo_7 [[buffer(2)]],uint _42 [[vertex_id]])
{
    uint _8 = _42 * 4u;
    return float4(float4(ssbo_7.data[_8], ssbo_7.data[_8 + 1u], ssbo_7.data[_8 + 2u], ssbo_7.data[_8 + 3u]));
}
)";
    auto check=[&](std::string a,std::string b,unsigned count){
        auto s=raw;
        auto i=s.find(a);
        assert(i!=std::string::npos);
        s.replace(i,a.size(),b);
        auto save=s;
        assert(MiniVectorReads(s)==count);
        if(count){
            assert(s.find("return float4(bbMiniFetch(ssbo_7.data, _8))")!=std::string::npos);
            auto once=s;
            assert(!MiniVectorReads(s)&&s==once);
        }else assert(s==save);
        return s;
    };
    for(auto arg : {"_42 * 4u","_42 * 12u","(_42 + 3u) * 4u","(_42 + 39u) * 12u"})
        check("_42 * 4u",arg,1);
    for(auto arg : {"_42 * 2u","_42 * 14u","_42 * 4u + 2u","bad * 4u","_42 * 0u"})
        check("_42 * 4u",arg,0);
    check("vertex ","fragment ",0);
    check("uint _8","int _8",0);
    check("float data","half data",0);
    check("const device","device",0);
    check("ssbo_7.data[_8 + 2u]","ssbo_6.data[_8 + 2u]",0);
    check("ssbo_7.data[_8 + 1u]","ssbo_7.data[_8 + 3u]",0);
    check("_8 + 3u","_8 + 4u",0);
    check("_8 + 3u","_9 + 3u",0);
    std::ofstream out("generated.metal");
    out<<check("_42 * 4u","_42 * 4u",1);
    assert(out.good());
    printf("Vector reads, stage and stride guards verified\n");
}
'''
if not __debug__:raise SystemExit("Run without -O")
with TemporaryDirectory() as tmp:
    d=Path(tmp)
    def run(*cmd):sp.run(cmd,check=True,cwd=d)
    (d/"test.cpp").write_text(stub+binding+"\n"+logic+main)
    run("xcrun","clang++","-std=c++20","-fsanitize=address,undefined","-O1","test.cpp","-o","host")
    run("./host")
    run("xcrun","-sdk","iphoneos","metal","-c","generated.metal","-o","probe.air")
    run("xcrun","clang++","-std=c++20","-O2","-fobjc-arc","-framework","Foundation",
        "-framework","Metal",here/"vector11.mm","-o","vector")
    run("./vector")
