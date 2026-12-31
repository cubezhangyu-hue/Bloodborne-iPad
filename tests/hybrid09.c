// SPDX-License-Identifier: GPL-3.0-or-later
#include "../mini/GraphicsPolicy.h"
#include <assert.h>
static MiniPlan base(void) {
    return bbPlan(2316,1512,BBMiniHybrid,1,4100,0,true,1,3);
}
static void clearEnv(void) {
    unsetenv("BB_PREP_WORKERS");
    unsetenv("BB_VK_RECORD_THREADS");
    unsetenv("BB_MINI_HOST_WAIT");
    unsetenv("BB_MINI_INDEX_READS");
}
static void checkDrawPolicy(MiniPlan p, int i) {
    for(int choice=0;choice<=5;choice++)for(int lean=0;lean<=1;lean++){
        clearEnv();
        bbDrawPolicy(p,choice,i,lean);
        const bool selected=choice==BBFramesHybrid && i==BBHybridDetail;
        if(lean || selected){
            assert(!strcmp(getenv("BB_PREP_WORKERS"),"0"));
            assert(!strcmp(getenv("BB_VK_RECORD_THREADS"),"1"));
        }else assert(!getenv("BB_PREP_WORKERS") && !getenv("BB_VK_RECORD_THREADS"));
        if(selected)assert(!strcmp(getenv("BB_MINI_HOST_WAIT"),"target"));
        else assert(!getenv("BB_MINI_HOST_WAIT"));
        if(selected)assert(!strcmp(getenv("BB_MINI_INDEX_READS"),"1"));
        else assert(!getenv("BB_MINI_INDEX_READS"));
    }
    clearEnv();
    setenv("BB_PREP_WORKERS","2",1);
    setenv("BB_MINI_HOST_WAIT","yield",1);
    setenv("BB_MINI_INDEX_READS","0",1);
    bbDrawPolicy(p,BBFramesHybrid,i,false);
    assert(!strcmp(getenv("BB_PREP_WORKERS"),"2"));
    assert(!strcmp(getenv("BB_MINI_HOST_WAIT"),"yield"));
    assert(!strcmp(getenv("BB_MINI_INDEX_READS"),"0"));
    clearEnv();
}
static void validate(int i,const char* resolution) {
    MiniPlan p=base();
    assert(bbHybridIndex(i)==i);
    assert(bbHybridPlan(&p,i,4100,0,1,3));
    checkDrawPolicy(p,i);
    bool high=i!=BBHybridClassic;
    assert(bbEnhancedHybrid(p,BBFramesHybrid,i)==high);
    assert(bbEnhanced504(p,BBFramesHybrid,i)==(i==BBHybridDetail));
    for(int j=0;j<=5;j++)if(j!=BBFramesHybrid)assert(!bbEnhanced504(p,j,i));
    MiniPlan different=p;
    different.width=1158;different.height=756;
    assert(!bbEnhanced504(different,BBFramesHybrid,i));
    different=p;different.spatial=false;
    assert(!bbEnhanced504(different,BBFramesHybrid,i));
    assert(!bbEnhancedHybrid(p,BBFramesHD,i));
    assert(!bbEnhancedHybrid(p,BBFrames1008,i));
    assert(!strcmp(bbSceneEffects(BBFramesHybrid,high,true),high?"clear":"aa"));
    assert(!strcmp(bbSceneFilter(BBFramesHybrid,high),high?"4":"0"));
    assert(bbSceneEffects(BBFramesHybrid,high,false)==NULL);
    assert(!bbCanInterpolate(p,false,BBFramesHybrid));
    for(int j=0;j<=5;j++)assert(bbCanInterpolate(p,true,j)==(j==BBFramesHybrid));
    bbSetGraphics(p);
    bbChooseFrames(p,true,BBFramesHybrid);
    assert(!strcmp(getenv("BB_RENDER_RES"),resolution));
    assert(!strcmp(getenv("BB_MINI_SPATIAL"),"1"));
    assert(!strcmp(getenv("BB_OUTPUT_RES"),"1544x1008"));
    assert(!strcmp(getenv("BB_UPSCALER"),"metalfx"));
    assert(!strcmp(getenv("BB_MINI_FRAMEGEN"),"1"));
    assert(!strcmp(getenv("BB_FPS"),"60"));
    assert(!strcmp(getenv("BB_FPS_LIMIT"),"30"));
    bbChooseFrames(p,true,BBFramesReal);
    assert(!strcmp(getenv("BB_MINI_FRAMEGEN"),"0"));
    assert(!strcmp(getenv("BB_FPS_LIMIT"),"60"));
    p.spatial=false;
    assert(!bbCanInterpolate(p,true,BBFramesHybrid));
    assert(!bbEnhancedHybrid(p,BBFramesHybrid,i));
    assert(!bbHybridPlan(&p,i,4100,0,1,3));
    p=base();const MiniPlan initial=p;
    assert(!bbHybridPlan(&p,i,4100,3,1,3));
    assert(!bbHybridPlan(&p,i,1900,0,1,3));
    assert(!bbHybridPlan(&p,i,4100,0,1,1.1));
    assert(!bbHybridPlan(&p,i,4100,0,2.1,3));
    if(i>=BBHybridMiddle){
        assert(!bbHybridPlan(&p,i,4100,2,1,3));
        assert(!bbHybridPlan(&p,i,3200,0,1,3));
    }
    assert(p.width==initial.width && p.height==initial.height);
    p.width+=2;
    assert(!bbCanInterpolate(p,true,BBFramesHybrid));
    p=base();
    assert(bbHybridPlan(&p,i,4100,0,1,3));
    assert(p.outWidth==1544 && p.outHeight==1008);
    assert(bbCanInterpolate(p,true,BBFramesHybrid));
    p.outWidth=1256;p.outHeight=820;
    assert(!bbCanInterpolate(p,true,BBFramesHybrid));
    p.outWidth=1158;p.outHeight=756;
    assert(!bbCanInterpolate(p,true,BBFramesHybrid));
    p.spatial=false;
    assert(!bbEnhancedHybrid(p,BBFramesHybrid,i));
}
int main(void) {
    assert(bbHybridIndex(-1)==BBHybridDetail && bbHybridIndex(99)==BBHybridDetail);
    assert(bbEnhancedHybrid(base(),BBFramesReal,BBHybridClassic));
    assert(!strcmp(bbSceneEffects(BBFramesHD,false,true),"materials"));
    assert(!strcmp(bbSceneFilter(BBFrames1080,false),"4"));
    assert(!strcmp(bbSceneFilter(BBFramesReal,false),"0"));
    assert(bbFramePreference(4)==BBFramesHD && bbFramePreference(3)==BBFramesHybrid);
    MiniPlan p=base();
    assert(!bbHybridPlan(&p,-1,4100,0,1,3));
    assert(!bbHybridPlan(&p,BBHybridCount,4100,0,1,3));
    validate(BBHybridClassic,"772x504");
    validate(BBHybridDetail,"772x504");
    validate(BBHybridMiddle,"966x630");
    validate(BBHybridHigh,"1158x756");
    puts("PASS hybrid modes, model detail and filtering, frame cap, MetalFX, thermal fallback and independent preferences");
}
