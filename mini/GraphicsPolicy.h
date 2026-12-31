// SPDX-License-Identifier: GPL-3.0-or-later
// Bloodborne only: the port patches scene dimensions during startup. Never resize a live guest.
#pragma once
#include <math.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
enum { BBMiniAuto, BBMiniQuality, BBMiniBalanced, BBMiniFast, BBMiniSafe, BBMiniHybrid, BBMiniDouble, BBMiniPerformance, BBMiniPrecision, BBMiniModeCount };
// Preserve the original eight indices stored in renderMode. Precision is HD only.
enum { BBMiniRealCount = BBMiniPerformance+1 };
typedef struct {
    int width,height,outWidth,outHeight,tier,preset;
    bool temporal,nearest,spatial;
} MiniPlan;
static int bbEven(double x){return 2*(int)lrint(x*.5);}
static int bbLimit(int x,int a,int b){return x<a?a:(x>b?b:x);}
static MiniPlan bbPlan(int screenWidth,int screenHeight,int mode,int previousTier,
                       unsigned long long availableMiB,int thermal,bool fx,float minRatio,float maxRatio) {
    if(screenWidth<screenHeight){int t=screenWidth;screenWidth=screenHeight;screenHeight=t;}
    if(screenWidth<320||screenHeight<320){screenWidth=2316;screenHeight=1512;}
    int tier=mode==BBMiniAuto?bbLimit(previousTier,0,3):
             (mode==BBMiniQuality || mode==BBMiniPrecision)?3:mode==BBMiniBalanced?2:(mode==BBMiniFast || mode==BBMiniHybrid || mode==BBMiniDouble || mode==BBMiniPerformance)?1:0;
    if(thermal>=3 || (availableMiB && availableMiB<2200))tier=0;
    else if(thermal>=2 || (availableMiB && availableMiB<3000))tier=bbLimit(tier,0,1);
    else if(mode==BBMiniAuto && (thermal>0 || (availableMiB && availableMiB<3600)))tier=bbLimit(tier,0,2);
    int h=bbLimit(screenHeight,320,1512)&~1;
    int w=bbEven((double)screenWidth*h/screenHeight);
    const int preset=tier==3?1:tier==2?3:tier==1?4:0;
    const double factor=tier==3?1.5:tier==2?2.:3.;
    if(factor==2.){w=4*(int)lrint(w/4.);h=4*(int)lrint(h/4.);}
    const int rw=bbEven(w/factor),rh=bbEven(h/factor);
    const float x=(float)w/rw,y=(float)h/rh;
    if(mode==BBMiniPrecision){
        if(fx && tier==3 && screenWidth==2316 && screenHeight==1512 &&
           minRatio<=1512.f/888.f && maxRatio>=2316.f/1360.f)
            return (MiniPlan){1360,888,2316,1512,3,2,true,false,false};
        tier=0; // Do not present 1008p as the 888p setting.
    }
    // The panel has an odd quarter-width, so the scene uses the nearest even width.
    // Metal may align its input texture to 580x380, while the game is set to 580x378.
    if(fx && tier==1 && mode==BBMiniPerformance && screenWidth==2316 && screenHeight==1512 &&
       minRatio<=1158.0f/580.0f && maxRatio>=2.0f)
        return (MiniPlan){580,378,1158,756,1,3,true,false,false};
    if(fx && tier==1 && (mode==BBMiniHybrid || mode==BBMiniDouble || mode==BBMiniAuto) && screenWidth==2316 && screenHeight==1512 &&
       minRatio<=2.0f && maxRatio>=2.0f)
        return (MiniPlan){772,504,1544,1008,1,3,true,false,mode==BBMiniHybrid};
    if(fx && tier>0 && x>=minRatio-.001f && x<=maxRatio+.001f &&
       y>=minRatio-.001f && y<=maxRatio+.001f)
        return (MiniPlan){rw,rh,w,h,tier,preset,true,false,false};
    // No implicit stretch to an intermediate size if this device lacks the chosen ratio.
    // Keep the game's display at scene resolution. Only the presentation pass expands it.
    int nw=bbEven(screenWidth/3.),nh=bbEven(screenHeight/3.);
    bool exact=nw*3==screenWidth && nh*3==screenHeight;
    return (MiniPlan){nw,nh,nw,nh,0,0,false,exact,false};
}
// Stable frame-stat windows from the previous session, excluding menus/loads and long stalls.
// No unsupported live-changing resolution or frame interpolation. Changes apply at next launch.
static int bbPreviousTier(const char *logPath,int last) {
    FILE *f=fopen(logPath,"r");if(!f)return last;
    char line[4096];int n=0,slow=0,fast=0,seen=0;bool failed=false;
    while(fgets(line,sizeof line,f)){
        if(strstr(line,"Upscaler: MetalFX failed;")||strstr(line,"Upscaler: MetalFX unavailable here"))failed=true;
        const char *s=strstr(line,"Frame stats: ");
        if(!s)continue;
        double fps=0,worst=0,draws=0;
        const char *g=strstr(s,"us/draw, ");
        if(sscanf(s,"Frame stats: %lf FPS, worst frame %lf ms",&fps,&worst)!=2 || !g ||
           sscanf(g,"us/draw, %lf draws/frame",&draws)!=1 || draws<350 || fps<8 ||
           fps>62 || worst>450 || ++seen<=3)continue;
        ++n;if(fps<53)++slow;if(fps>=58.5 && worst<75)++fast;
    }
    fclose(f);
    if(failed)return 0;
    if(n>=6 && slow*3>=n*2)return bbLimit(last-1,1,3);
    if(n>=12 && fast*10>=n*9)return bbLimit(last+1,1,3);
    return last;
}
static void bbSetGraphics(MiniPlan p) {
    char scene[40],out[40],preset[12];
    snprintf(scene,sizeof scene,"%dx%d",p.width,p.height);
    snprintf(out,sizeof out,"%dx%d",p.outWidth,p.outHeight);
    snprintf(preset,sizeof preset,"%d",p.preset);
    setenv("BB_RENDER_RES",scene,1);setenv("BB_OUTPUT_RES",out,1);
    setenv("BB_UPSCALER",p.temporal?"metalfx":"off",1);
    setenv("BB_UPSCALE_PRESET",preset,1);
    const bool intermediate=p.temporal && !p.spatial && p.outWidth==1544 && p.outHeight==1008;
    const bool half=p.temporal && !p.spatial && p.outWidth==1158 && p.outHeight==756;
    const bool fhd=p.temporal && !p.spatial && p.outWidth==1654 && p.outHeight==1080;
    setenv("BB_MINI_SPATIAL",p.spatial?"1":intermediate?"2":half?"3":fhd?"4":"0",1);
    setenv("BB_MINI_NEAREST",p.nearest?"1":"0",1);
    setenv("BB_FPS","60",1);setenv("BB_FPS_LIMIT","60",1);setenv("BB_FRAME_HOOKS","1",1);
    setenv("BB_VBLANK_HZ","60",1);setenv("BB_FRAME_STATS","1",1);
    fprintf(stderr,"BB Mini: target 60, scene %s, output %s, %s tier %d\n",scene,out,p.temporal?"MetalFX Temporal":"direct",p.tier);
}

// Two-stage modes interpolate before the final spatial scaling pass.
// Keep saved values for the first five modes. Both adjustable choices use
// the same scene controls and never overwrite the independent real-frame mode.
enum { BBFramesReal, BBFrames756, BBFrames1008, BBFramesHybrid, BBFrames1080, BBFramesHD };
// miniInterpolationV1 value 4 has always meant 1512p. The swap is its own
// inverse, so this converts either direction without a destructive migration.
static int bbFramePreference(int index) {
    if(index<0 || index>5)return BBFramesReal;
    return index==4?5:index==5?4:index;
}
static bool bbAdjustable(int choice){return choice==BBFramesHD || choice==BBFrames1080;}
// A separate preference, never an index into the real-frame or single-pass
// HD lists. Index 0 was not persisted by older builds. Start with full models.
enum { BBHybridClassic, BBHybridDetail, BBHybridMiddle, BBHybridHigh, BBHybridCount };
static int bbHybridIndex(int value) {
    return value>=0 && value<BBHybridCount ? value : BBHybridDetail;
}
static bool bbHybridSize(int w,int h) {
    return (w==772 && h==504) || (w==966 && h==630) || (w==1158 && h==756);
}
static bool bbHybridTarget(MiniPlan p) {
    return p.outWidth==1544 && p.outHeight==1008;
}
static bool bbHybridPlan(MiniPlan *p,int index,unsigned long long availableMiB,
                         int thermal,float minRatio,float maxRatio) {
    if(!p || !p->temporal || p->nearest || !p->spatial || !bbHybridTarget(*p) ||
       p->height!=504 || p->width!=772 || p->preset!=3 ||
       index<0 || index>=BBHybridCount || thermal>=3 ||
       (availableMiB && availableMiB<2200))return false;
    if(index>=BBHybridMiddle && (thermal>=2 || (availableMiB && availableMiB<3600)))return false;
    const int h=index==BBHybridHigh?756:index==BBHybridMiddle?630:504;
    const int w=h==756?1158:h==630?966:772;
    if((float)p->outWidth/w<minRatio || (float)p->outHeight/h<minRatio ||
       (float)p->outWidth/w>maxRatio || (float)p->outHeight/h>maxRatio)return false;
    p->width=w;p->height=h;
    return true;
}
static bool bbEnhancedHybrid(MiniPlan p,int choice,int index) {
    return p.temporal && p.spatial && bbHybridTarget(p) &&
        bbHybridSize(p.width,p.height) &&
        (choice==BBFramesReal || (choice==BBFramesHybrid && index>BBHybridClassic && index<BBHybridCount));
}
// A reduced draw-preparation thread count does not change any material, model
// or light settings. Keep this policy specific to enhanced 504p with FI.
static bool bbEnhanced504(MiniPlan p,int choice,int index) {
    return choice==BBFramesHybrid && index==BBHybridDetail &&
        p.width==772 && p.height==504 && bbEnhancedHybrid(p,choice,index);
}
// Applied once, immediately before starting the game. Keep existing QA
// overrides and the low-effects defaults for every other scene size.
static void bbDrawPolicy(MiniPlan p,int choice,int index,bool lean) {
    const bool selected=bbEnhanced504(p,choice,index);
    if(lean || selected){
        setenv("BB_PREP_WORKERS","0",0);
        setenv("BB_VK_RECORD_THREADS","1",0);
    }
    if(selected){
        setenv("BB_MINI_HOST_WAIT","target",0);
        setenv("BB_MINI_INDEX_READS","1",0);
        // These paths preserve all graphics settings and the 30 Hz game step.
        setenv("BB_MINI_FIXED30","1",0);
        setenv("BB_MINI_EARLY_WAIT","1",0);
        setenv("BB_MINI_CONST","3",0);
        setenv("BB_MINI_QUICK_CALLS","1",0);
        setenv("BB_MINI_504_NATIVE","1",0);
        setenv("BB_MINI_EFFECT_CALLS","1",0);
        setenv("BB_MINI_WIDE","1",0);
        setenv("BB_MINI_SEMA","3",0);
        setenv("BB_MINI_DEADLINE","3",0);
        setenv("BB_MINI_LANES","3",0);
        setenv("BB_MINI_VECTOR","1",0);
        setenv("BB_MINI_COMMANDS","2",0);
    }
}
static const char* bbSceneEffects(int choice,bool enhanced,bool lean) {
    if(!lean)return NULL;
    return enhanced?"clear":bbAdjustable(choice)?"materials":"aa";
}
static const char* bbSceneFilter(int choice,bool enhanced) {
    return enhanced || bbAdjustable(choice) ? "4" : "0";
}
static MiniPlan bbHDOutput(MiniPlan p,int choice,float minRatio,float maxRatio) {
    if(choice!=BBFrames1080 || !p.temporal || p.nearest || p.spatial ||
       p.width<=0 || p.height<=0 || p.outWidth!=2316 || p.outHeight!=1512)return p;
    const float sx=1654.0f/p.width,sy=1080.0f/p.height;
    if(sx>=minRatio && sx<=maxRatio && sy>=minRatio && sy<=maxRatio) {
        p.outWidth=1654;p.outHeight=1080;
    }
    return p;
}
static const int bbHDChoices[]={BBMiniQuality,BBMiniPrecision,BBMiniBalanced,BBMiniFast};
enum { BBMiniHDCount = sizeof(bbHDChoices)/sizeof(bbHDChoices[0]) };
static int bbHDIndex(int mode){
    for(int i=0;i<BBMiniHDCount;i++)if(bbHDChoices[i]==mode)return i;
    return -1;
}
static bool bbIsHDMode(int mode){return bbHDIndex(mode)>=0;}
static int bbHDPreset(int mode){
    return bbIsHDMode(mode) ? mode : BBMiniPrecision;
}
static int bbModeForFrames(int choice){
    return choice==BBFrames756 ? BBMiniPerformance : choice==BBFrames1008 ? BBMiniDouble :
           choice==BBFramesHybrid ? BBMiniHybrid : bbAdjustable(choice) ? bbHDPreset(-1) : -1;
}
static bool bbCanInterpolate(MiniPlan p,bool supported,int choice){
    if(!supported || p.nearest || !p.temporal || p.spatial!=(choice==3))return false;
    if(choice==1)return p.width==580 && p.height==378 && p.outWidth==1158 && p.outHeight==756;
    if(choice==BBFramesHybrid)return p.preset==3 && bbHybridTarget(p) &&
                                        bbHybridSize(p.width,p.height);
    if(choice==BBFrames1008)return p.width==772 && p.height==504 && p.outWidth==1544 && p.outHeight==1008;
    if((choice==BBFramesHD && p.outWidth==2316 && p.outHeight==1512) ||
       (choice==BBFrames1080 && p.outWidth==1654 && p.outHeight==1080))
        return (p.width==772 && p.height==504 && p.preset==4) ||
               (p.width==1158 && p.height==756 && p.preset==3) ||
               (p.width==1360 && p.height==888 && p.preset==2) ||
               (p.width==1544 && p.height==1008 && p.preset==1);
    return false;
}
static void bbChooseFrames(MiniPlan p,bool supported,int choice){
    bool fi=bbCanInterpolate(p,supported,choice);
    setenv("BB_MINI_FRAMEGEN",fi?"1":"0",1);
    setenv("BB_FPS_LIMIT",fi?"30":"60",1);
    // Preserve a 60 Hz display, the unlocked game hooks and the time-based step.
    // A generated frame never advances simulation.
    if(fi)fprintf(stderr,"BB Mini: MetalFX FI 30 game, up to 60 displayed\n");
}
