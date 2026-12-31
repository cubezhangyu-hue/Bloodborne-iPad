// SPDX-License-Identifier: GPL-3.0-or-later
// iPad front end for the bloodborne-native runtime. No JIT, server, WebKit or game assets.
#import <UIKit/UIKit.h>
#import <Metal/Metal.h>
#if !TARGET_OS_SIMULATOR
#import <MetalFX/MetalFX.h>
#endif
#include "GraphicsPolicy.h"
#import "EffectPresets.h"
#import <GameController/GameController.h>
#import <CommonCrypto/CommonDigest.h>
#import <os/proc.h>
#import <dlfcn.h>
#import <sys/stat.h>
#import <sys/sysctl.h>
#include <errno.h>
#include <unistd.h>

#if !TARGET_OS_SIMULATOR
extern int bb_ios_start_game(const char *);
#endif

static UIColor *tint(unsigned rgb) {
    return [UIColor colorWithRed:((rgb>>16)&255)/255.0 green:((rgb>>8)&255)/255.0 blue:(rgb&255)/255.0 alpha:1];
}
static NSString *docs(void) {return NSSearchPathForDirectoriesInDomains(NSDocumentDirectory,NSUserDomainMask,YES).firstObject;}
static NSString *bundle(NSString *path) {return [NSBundle.mainBundle.bundlePath stringByAppendingPathComponent:path];}
static NSString *path(NSString *rel) {return [docs() stringByAppendingPathComponent:rel];}
static BOOL enabled(const char *key) {
    const char *v=getenv(key);
    return v && !strcmp(v,"1");
}
static NSInteger countNormalSaves(void){
    NSString *root=path(@"user/savedata");
    NSFileManager *fm=NSFileManager.defaultManager;
    struct stat st;
    if(lstat(root.fileSystemRepresentation,&st))return errno==ENOENT?0:-1;
    if(!S_ISDIR(st.st_mode))return -1;
    NSArray *entries=[fm subpathsOfDirectoryAtPath:root error:nil];
    if(!entries)return -1;
    NSInteger count=0;
    for(NSString *e in entries){
        if(lstat([root stringByAppendingPathComponent:e].fileSystemRepresentation,&st))return -1;
        if(!S_ISDIR(st.st_mode))count++;
    }
    return count;
}
static NSString *hexSHA(NSString *file) {
    NSInputStream *s=[NSInputStream inputStreamWithFileAtPath:file]; [s open];
    uint8_t bytes[32768],result[CC_SHA256_DIGEST_LENGTH]; NSInteger n;
    CC_SHA256_CTX ctx; CC_SHA256_Init(&ctx);
    while((n=[s read:bytes maxLength:sizeof bytes])>0)CC_SHA256_Update(&ctx,bytes,(CC_LONG)n);
    [s close];if(n<0)return nil;CC_SHA256_Final(result,&ctx);
    NSMutableString *h=[NSMutableString new];for(int i=0;i<CC_SHA256_DIGEST_LENGTH;i++)[h appendFormat:@"%02x",result[i]];
    return h;
}
static BOOL regular(NSString *p,unsigned long long expected) {
    struct stat st;
    return !lstat(p.fileSystemRepresentation,&st)&&S_ISREG(st.st_mode)&&st.st_size==expected;
}
static NSDictionary *readManifest(void) {
    NSData *data=[NSData dataWithContentsOfFile:bundle(@"Game.json")];
    if (!data) return nil;
    id value=[NSJSONSerialization JSONObjectWithData:data options:0 error:nil];
    return [value isKindOfClass:NSDictionary.class]?value:nil;
}
static BOOL testMetal(NSString **status) {
    id<MTLDevice> d=MTLCreateSystemDefaultDevice();
    if(!d){*status=@"未检测到 Metal 设备";return NO;}
    id<MTLCommandQueue> q=[d newCommandQueue];
    id<MTLBuffer> b=[d newBufferWithLength:16384 options:MTLResourceStorageModeShared];
    if(!q||!b){*status=@"暂时无法分配绘图缓冲区";return NO;}
    id<MTLCommandBuffer> c=q.commandBuffer;
    id<MTLBlitCommandEncoder> e=c.blitCommandEncoder;
    [e fillBuffer:b range:NSMakeRange(0,b.length) value:0x5a];[e endEncoding];
    [c commit];[c waitUntilCompleted];
    BOOL ok=c.status==MTLCommandBufferStatusCompleted;
    const unsigned char *bytes=b.contents;
    for(int i=0;ok && i<b.length;i++)ok=bytes[i]==0x5a;
    *status=ok?d.name:@"GPU 写入校验失败";
    return ok;
}
static BOOL testLibrary(NSDictionary *manifest,NSString **status) {
#if TARGET_OS_SIMULATOR
    *status=@"需在 iPad 实机加载";
    return NO;
#else
    NSString *lib=bundle(@"Frameworks/librecomp.dylib");
    if(!manifest || ![NSFileManager.defaultManager fileExistsAtPath:lib]){
        *status=@"待从你的 1.09 版生成";return NO;
    }
    void *handle=dlopen(lib.fileSystemRepresentation,RTLD_NOW|RTLD_LOCAL);
    if(!handle){fprintf(stderr,"BB Mini: %s\n",dlerror());*status=@"载入失败，请检查签名";return NO;}
    BOOL ok=dlsym(handle,"bb_recomp_init")!=NULL && [manifest[@"api"] intValue]==4;
    dlclose(handle);
    *status=ok?@"已载入 · ARM64":@"接口版本不匹配";
    return ok;
#endif
}
static BOOL testGame(NSDictionary *manifest,NSString **status) {
    if(![NSFileManager.defaultManager fileExistsAtPath:path(@"game/eboot.bin")]){
        *status=@"等待导入游戏目录";return NO;
    }
    if(!manifest){*status=@"待在 Mac 上校验版本";return NO;}
    NSDictionary *sizes=manifest[@"sizes"],*hash=manifest[@"hashes"];
    if(!sizes.count||!hash[@"eboot.bin"]||!hash[@"sce_module/libc.prx"]||!hash[@"sce_module/libSceFios2.prx"]){
       *status=@"清单不完整";return NO;
    }
    NSString *root=path(@"game");
    for(NSString *item in sizes) @autoreleasepool{
        if(!regular([root stringByAppendingPathComponent:item],[sizes[item] unsignedLongLongValue])){
            *status=[NSString stringWithFormat:@"待补齐 %@",item.lastPathComponent];return NO;
        }
    }
    for(NSString *item in hash) if(![hexSHA([root stringByAppendingPathComponent:item]) isEqual:hash[item]]){
        *status=@"程序文件与本次构建不匹配";return NO;
    }
    [[NSURL fileURLWithPath:root isDirectory:YES] setResourceValue:@YES forKey:NSURLIsExcludedFromBackupKey error:nil];
    // Hash the complete transfer once per manifest. The ordinary check still
    // validates every size and hashes the core files on every launch.
    NSString *manifestDigest=hexSHA(bundle(@"CheckFiles.json"));
    NSString *verified=[NSUserDefaults.standardUserDefaults stringForKey:@"localDigest"];
    if(!manifestDigest){*status=@"缺少完整校验表";return NO;}
    if(enabled("BB_VERIFY_CONTENT") || ![manifestDigest isEqual:verified]){
        [NSUserDefaults.standardUserDefaults removeObjectForKey:@"localDigest"];
        NSData *data=[NSData dataWithContentsOfFile:bundle(@"CheckFiles.json")];
        NSDictionary *full=data?[NSJSONSerialization JSONObjectWithData:data options:0 error:nil]:nil;
        if(full.count!=sizes.count){*status=@"缺少完整校验表";return NO;}
        for(NSString *name in [sizes.allKeys sortedArrayUsingSelector:@selector(compare:)]) @autoreleasepool {
            if(![hexSHA([root stringByAppendingPathComponent:name]) isEqual:full[name]]) {
                *status=@"资源校验失败，请检查导入的游戏目录"; return NO;
            }
        }
        [NSUserDefaults.standardUserDefaults setObject:manifestDigest forKey:@"localDigest"];
    }
    *status=[NSString stringWithFormat:@"%@ · 1.09",manifest[@"title_id"]];
    return YES;
}

@interface MiniHome : UIViewController
@end
@implementation MiniHome {
    UILabel *hero,*overline,*subline,*headline,*foot,*render,*hint;
    UILabel *keys[3],*vals[3];
    UIView *panel,*separator[4],*accent;
    UIImageView *art;
    NSInteger coverTier;
    UISegmentedControl *scale,*hdScale,*hybridScale,*pacing;
    UILabel *targetLabel;
    BOOL canInterpolate;
    NSInteger realMode,hdMode,hybridMode;
    UILabel *steadyLabel,*meterLabel,*leanLabel;
    UISwitch *steady,*meter,*lean;
    UIButton *play,*refresh;
    BOOL checking,ready,started,canFX,canSpatial;
    int preferredTier;
    float minScale,maxScale;
    MiniPlan plan;
    NSString *language;
}
-(BOOL)prefersStatusBarHidden{return YES;}
-(UIInterfaceOrientationMask)supportedInterfaceOrientations{return UIInterfaceOrientationMaskLandscape;}
-(UILabel*)label:(NSString*)message size:(CGFloat)sz color:(unsigned)col weight:(UIFontWeight)w {
    UILabel *l=[UILabel new];l.text=message;l.font=[UIFont systemFontOfSize:sz weight:w];
    l.textColor=tint(col);l.adjustsFontSizeToFitWidth=YES;l.minimumScaleFactor=.68;
    [self.view addSubview:l];return l;
}
-(void)viewDidLoad {
    [super viewDidLoad];
    self.view.backgroundColor=tint(0x0d111a);
    // Read the original cover at runtime from the user's own local game.
    // The centre square of the 1080p background includes the complete logotype.
    // Keep this out of the application bundle and the source package.
    art=[UIImageView new];
    art.contentMode=UIViewContentModeScaleAspectFill;
    art.layer.cornerRadius=18;art.layer.cornerCurve=kCACornerCurveContinuous;
    art.layer.borderWidth=1.0/MAX(self.traitCollection.displayScale,1.0);
    art.layer.borderColor=[tint(0xe7dfb6) colorWithAlphaComponent:0.24].CGColor;
    art.clipsToBounds=YES;
    art.isAccessibilityElement=YES;
    art.accessibilityTraits=UIAccessibilityTraitImage;
    [self.view addSubview:art];
    panel=[UIView new];panel.backgroundColor=tint(0x161b24);panel.layer.cornerRadius=22;
    panel.layer.borderColor=tint(0x30353e).CGColor;panel.layer.borderWidth=1;[self.view addSubview:panel];
    accent=[UIView new];accent.backgroundColor=tint(0xc98460);[self.view addSubview:accent];
    overline=[self label:@"B L O O D B O R N E" size:15 color:0xe0aa82 weight:UIFontWeightMedium];
    hero=[self label:@"血源诅咒" size:45 color:0xf6eddf weight:UIFontWeightSemibold];
    hero.font=[UIFont fontWithName:@"SongtiSC-Bold" size:46]?:hero.font;
    subline=[self label:@"iPad 版   /   离线运行" size:16 color:0xb0b7c1 weight:UIFontWeightRegular];
    headline=[self label:@"启动检查" size:24 color:0xf6eddf weight:UIFontWeightSemibold];
    NSArray *labels=@[@"游戏文件",@"重编译库",@"Metal 图形"];
    for(int i=0;i<3;i++){
        keys[i]=[self label:labels[i] size:17 color:0xece7de weight:UIFontWeightRegular];
        vals[i]=[self label:@"检查中" size:16 color:0xc1b09e weight:UIFontWeightMedium];
        vals[i].textAlignment=NSTextAlignmentRight;
    }
    for(int i=0;i<4;i++){separator[i]=[UIView new];separator[i].backgroundColor=tint(0x343b47);[self.view addSubview:separator[i]];}
    render=[self label:@"画面模式" size:16 color:0xece7de weight:UIFontWeightRegular];
    scale=[[UISegmentedControl alloc]initWithItems:@[@"自动",@"画质",@"均衡",@"3×超分",@"3×整数",@"双级",@"2×超分",@"帧率"]];
    NSUserDefaults *prefs=NSUserDefaults.standardUserDefaults;
    steadyLabel=[self label:@"抑制闪烁" size:15 color:0xd5dce2 weight:UIFontWeightMedium];
    steadyLabel.textAlignment=NSTextAlignmentRight;
    steady=[UISwitch new];steady.onTintColor=tint(0x8b5a40);
    steady.accessibilityLabel=@"抑制闪烁";
    steady.accessibilityHint=@"关闭时域采样偏移，减轻高光和边缘的闪动";
    steady.on=![prefs boolForKey:@"allowJitter"];
    [steady addTarget:self action:@selector(updateSize) forControlEvents:UIControlEventValueChanged];
    [self.view addSubview:steady];
    meterLabel=[self label:@"显示负载" size:15 color:0xd5dce2 weight:UIFontWeightMedium];
    meterLabel.textAlignment=NSTextAlignmentRight;
    meter=[UISwitch new];meter.onTintColor=tint(0x8b5a40);
    meter.accessibilityLabel=@"显示负载";
    meter.accessibilityHint=@"在帧率下方显示 CPU 核心占用、Metal 执行时间和时间占比";
    meter.on=[prefs boolForKey:@"showMiniMeter"];
    [meter addTarget:self action:@selector(updateSize) forControlEvents:UIControlEventValueChanged];
    [self.view addSubview:meter];
    leanLabel=[self label:@"精简特效" size:15 color:0xd5dce2 weight:UIFontWeightMedium];
    leanLabel.textAlignment=NSTextAlignmentRight;
    lean=[UISwitch new];lean.onTintColor=tint(0x8b5a40);
    lean.accessibilityLabel=@"精简特效";
    lean.accessibilityHint=@"降低远处模型细节并关闭动态灯影、景深、模糊等特效，在同一分辨率下提高帧率";
    lean.on=![prefs boolForKey:@"originalEffects"];
    [lean addTarget:self action:@selector(updateSize) forControlEvents:UIControlEventValueChanged];
    [self.view addSubview:lean];
    scale.selectedSegmentIndex=[prefs objectForKey:@"renderMode"]?bbLimit((int)[prefs integerForKey:@"renderMode"],0,BBMiniRealCount-1):BBMiniFast;
    // An untouched launcher from the auto-default build saved its mode on layout.
    // If it has never started a normal session, use the measured 3x default once.
    if(![prefs objectForKey:@"appliedDefault5"]){
        if(![prefs objectForKey:@"wasAuto"] && scale.selectedSegmentIndex==BBMiniAuto &&
            countNormalSaves()==0)scale.selectedSegmentIndex=BBMiniFast;
        [prefs setBool:YES forKey:@"appliedDefault5"];
    }
    preferredTier=1;
    minScale=1;maxScale=2;
#if !TARGET_OS_SIMULATOR
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
    canFX=dev && [MTLFXTemporalScalerDescriptor supportsDevice:dev];
    canSpatial=dev && [MTLFXSpatialScalerDescriptor supportsDevice:dev];
    canInterpolate=canFX && [MTLFXFrameInterpolatorDescriptor supportsDevice:dev];
    if(canFX){
        minScale=[MTLFXTemporalScalerDescriptor supportedInputContentMinScaleForDevice:dev];
        maxScale=[MTLFXTemporalScalerDescriptor supportedInputContentMaxScaleForDevice:dev];
    }
    NSNumber *last=[prefs objectForKey:@"lastAutoTier"];
    if(last && [prefs boolForKey:@"wasAuto"])
        preferredTier=bbPreviousTier(path(@"bb-previous.log").fileSystemRepresentation,bbLimit(last.intValue,1,3));
#else
    // Layout checks only. testLibrary still fails in Simulator, so this path
    // cannot launch the game or yield any hardware performance samples.
    if(enabled("BB_PREVIEW_HD_LAYOUT")){
        canInterpolate=canSpatial=canFX=YES;minScale=1;maxScale=3;
    }
#endif
    [scale setEnabled:(canSpatial && canFX) forSegmentAtIndex:BBMiniHybrid];
    scale.selectedSegmentTintColor=tint(0x57443b);
    [scale setTitleTextAttributes:@{NSForegroundColorAttributeName:tint(0xe3dcce),NSFontAttributeName:[UIFont systemFontOfSize:14 weight:UIFontWeightMedium]} forState:UIControlStateNormal];
    [scale setTitleTextAttributes:@{NSForegroundColorAttributeName:tint(0xffe3bc)} forState:UIControlStateSelected];
    [scale addTarget:self action:@selector(scaleChanged) forControlEvents:UIControlEventValueChanged];[self.view addSubview:scale];
    realMode=scale.selectedSegmentIndex;
    hdMode=bbHDPreset((int)[prefs integerForKey:@"miniHDMode"]);
    hdScale=[[UISegmentedControl alloc] initWithItems:@[@"画质 1008p",@"精细 888p",@"均衡 756p",@"3× 超分 504p"]];
    hdScale.accessibilityLabel=@"高清插帧的内部分辨率";
    hdScale.selectedSegmentTintColor=scale.selectedSegmentTintColor;
    for(NSNumber *st in @[@(UIControlStateNormal),@(UIControlStateSelected)])
        [hdScale setTitleTextAttributes:[scale titleTextAttributesForState:st.unsignedIntegerValue] forState:st.unsignedIntegerValue];
    [hdScale addTarget:self action:@selector(hdChanged) forControlEvents:UIControlEventValueChanged];
    [self.view addSubview:hdScale];
    hybridScale=[[UISegmentedControl alloc] initWithItems:@[@"简化 504p",@"增强 504p",@"增强 630p",@"增强 756p"]];
    hybridScale.accessibilityLabel=@"双级插帧的模型细节和内部分辨率";
    hybridScale.selectedSegmentTintColor=scale.selectedSegmentTintColor;
    for(NSNumber *st in @[@(UIControlStateNormal),@(UIControlStateSelected)])
        [hybridScale setTitleTextAttributes:[scale titleTextAttributesForState:st.unsignedIntegerValue] forState:st.unsignedIntegerValue];
    hybridMode=([prefs objectForKey:@"miniHybridMode9"])?
        bbHybridIndex((int)[prefs integerForKey:@"miniHybridMode9"]):BBHybridDetail;
    [hybridScale addTarget:self action:@selector(hybridChanged) forControlEvents:UIControlEventValueChanged];
    [self.view addSubview:hybridScale];
    targetLabel=[self label:@"帧率模式" size:16 color:0xece7de weight:UIFontWeightRegular];
    pacing=[[UISegmentedControl alloc] initWithItems:@[@"真实帧",@"插帧 756p",@"插帧 1008p",@"双级插帧",@"插帧 1080p",@"插帧 1512p"]];
    pacing.apportionsSegmentWidthsByContent=YES;
    pacing.selectedSegmentTintColor=tint(0x57443b);
    [pacing setTitleTextAttributes:@{NSForegroundColorAttributeName:tint(0xe3dcce),NSFontAttributeName:[UIFont systemFontOfSize:14 weight:UIFontWeightMedium]} forState:UIControlStateNormal];
    [pacing setTitleTextAttributes:@{NSForegroundColorAttributeName:tint(0xffe3bc)} forState:UIControlStateSelected];
    pacing.accessibilityLabel=@"帧率模式";
    pacing.accessibilityHint=@"插帧会降低操作响应速度，优先操作时请选择真实帧";
    pacing.selectedSegmentIndex=bbFramePreference((int)[prefs integerForKey:@"miniInterpolationV1"]);
    // Keep the saved frame path. The hybrid preset now has its own scene list.
    [pacing addTarget:self action:@selector(framesChanged) forControlEvents:UIControlEventValueChanged];
    [self.view addSubview:pacing];
    hint=[self label:@"" size:14 color:0xaab4c2 weight:UIFontWeightRegular];
    foot=[self label:@"" size:15 color:0xc2c8d0 weight:UIFontWeightRegular];foot.numberOfLines=2;
    play=[UIButton buttonWithType:UIButtonTypeSystem];play.layer.cornerRadius=13;
    play.titleLabel.font=[UIFont systemFontOfSize:18 weight:UIFontWeightSemibold];
    [play setTitle:@"开始游戏" forState:UIControlStateNormal]; [play setTitleColor:tint(0x1b1714) forState:UIControlStateNormal];
    [play setTitleColor:tint(0xb2b9c3) forState:UIControlStateDisabled];[play addTarget:self action:@selector(start) forControlEvents:UIControlEventTouchUpInside];
    [self.view addSubview:play];
    refresh=[UIButton buttonWithType:UIButtonTypeSystem];[refresh setTitle:@"重新检查" forState:UIControlStateNormal];
    refresh.tintColor=tint(0xe4b88e);[refresh addTarget:self action:@selector(verify) forControlEvents:UIControlEventTouchUpInside];[self.view addSubview:refresh];
    [NSNotificationCenter.defaultCenter addObserver:self selector:@selector(refreshThermal:)
        name:NSProcessInfoThermalStateDidChangeNotification object:nil];
    [self updateSize];[self verify];
}
-(void)refreshThermal:(NSNotification *)note {
    dispatch_async(dispatch_get_main_queue(),^{
        // Only update choices on the launcher. Never resize a running game.
        if(self->started)return;
        [self updateSize];
    });
}
-(void)framesChanged {
    if(pacing.selectedSegmentIndex==0)scale.selectedSegmentIndex=realMode;
    [self updateSize];
    [NSUserDefaults.standardUserDefaults setInteger:bbFramePreference((int)pacing.selectedSegmentIndex) forKey:@"miniInterpolationV1"];
}
-(void)hdChanged {
    NSInteger i=hdScale.selectedSegmentIndex;
    if(!bbAdjustable((int)pacing.selectedSegmentIndex) || i<0 || i>=BBMiniHDCount)return;
    hdMode=bbHDChoices[i];
    [NSUserDefaults.standardUserDefaults setInteger:hdMode forKey:@"miniHDMode"];
    [self updateSize];
}
-(void)hybridChanged {
    NSInteger i=hybridScale.selectedSegmentIndex;
    if(pacing.selectedSegmentIndex!=BBFramesHybrid || i<0 || i>=BBHybridCount)return;
    hybridMode=i;
    [NSUserDefaults.standardUserDefaults setInteger:i forKey:@"miniHybridMode9"];
    [self updateSize];
}
-(void)scaleChanged {
    [self updateSize];
}
-(void)updateSize {
    CGRect r=self.view.window.screen.nativeBounds;
    if(CGRectIsEmpty(r))r=UIScreen.mainScreen.nativeBounds;
    unsigned long long available=os_proc_available_memory()>>20;
    int thermal=(int)NSProcessInfo.processInfo.thermalState;
    MiniPlan hybridBase=bbPlan((int)r.size.width,(int)r.size.height,BBMiniHybrid,
        preferredTier,available,thermal,canFX,minScale,maxScale);
    for(int i=0;i<BBHybridCount;i++){
        MiniPlan test=hybridBase;
        BOOL supported=canSpatial && bbHybridPlan(&test,i,available,thermal,minScale,maxScale) &&
            bbCanInterpolate(test,canInterpolate,BBFramesHybrid);
        [hybridScale setEnabled:supported forSegmentAtIndex:i];
    }
    for(NSInteger i=1;i<pacing.numberOfSegments;i++){
        int mode=bbAdjustable((int)i)?(int)hdMode:bbModeForFrames((int)i);
        MiniPlan option=bbPlan((int)r.size.width,(int)r.size.height,mode,
            preferredTier,available,thermal,canFX,minScale,maxScale);
        option=bbHDOutput(option,(int)i,minScale,maxScale);
        BOOL allowed=(i!=BBFramesHybrid || canSpatial) && bbCanInterpolate(option,canInterpolate,(int)i);
        if(bbAdjustable((int)i) && (thermal>=2 || (available && available<3600)))allowed=NO;
        [pacing setEnabled:allowed forSegmentAtIndex:i];
        if(!allowed && pacing.selectedSegmentIndex==i){
            pacing.selectedSegmentIndex=0;scale.selectedSegmentIndex=realMode;
        }
    }
    int choice=(int)pacing.selectedSegmentIndex;
    if(bbAdjustable(choice))scale.selectedSegmentIndex=hdMode==BBMiniPrecision?BBMiniQuality:hdMode;
    else if(choice)scale.selectedSegmentIndex=bbModeForFrames(choice);
    else realMode=scale.selectedSegmentIndex;
    pacing.enabled=!started;
    for(int i=0;i<BBMiniRealCount;i++){
        BOOL visible=i!=BBMiniHybrid || (canSpatial && canFX);
        [scale setEnabled:visible forSegmentAtIndex:i];
    }
    for(int i=0;i<BBMiniHDCount;i++){
        MiniPlan hd=bbPlan((int)r.size.width,(int)r.size.height,bbHDChoices[i],
            preferredTier,available,thermal,canFX,minScale,maxScale);
        hd=bbHDOutput(hd,choice,minScale,maxScale);
        [hdScale setEnabled:bbCanInterpolate(hd,canInterpolate,choice) forSegmentAtIndex:i];
    }
    hdScale.hidden=!bbAdjustable(choice);
    hybridScale.hidden=choice!=BBFramesHybrid;
    scale.hidden=!hdScale.hidden || !hybridScale.hidden;
    hybridScale.selectedSegmentIndex=hybridMode;
    hybridScale.enabled=!started && !hybridScale.hidden;
    hdScale.selectedSegmentIndex=bbHDIndex((int)hdMode);
    hdScale.enabled=!started && bbAdjustable(choice);
    scale.enabled=!started && !choice;
    scale.alpha=choice && !bbAdjustable(choice)?.55:1.;
    lean.accessibilityHint=bbAdjustable(choice)?@"保留模型细节、抗锯齿和环境光遮蔽，关闭动态阴影、反射和模糊":@"降低远处模型细节并关闭动态灯影、景深和模糊等特效";
    int selected=bbAdjustable(choice)?(int)hdMode:(int)scale.selectedSegmentIndex;
    if(selected==BBMiniHybrid && !canSpatial)selected=BBMiniFast;
    plan=bbPlan((int)r.size.width,(int)r.size.height,selected,preferredTier,
       available,thermal,canFX,minScale,maxScale);
    if(choice==BBFramesHybrid && !bbHybridPlan(&plan,(int)hybridMode,available,thermal,minScale,maxScale)){
        // Never launch the lower resolution under a selected high label. Retain
        // the saved choice so it becomes available again after cooling down.
        hybridScale.selectedSegmentIndex=BBHybridDetail;
    }
    if(bbEnhancedHybrid(plan,choice,(int)hybridScale.selectedSegmentIndex))
        lean.accessibilityHint=@"保留原版模型、4 倍各向异性过滤和抗锯齿，精简阴影、反射和模糊等特效";
    plan=bbHDOutput(plan,choice,minScale,maxScale);
    steady.enabled=plan.temporal && !started;
    meter.enabled=!started;lean.enabled=!started;
    [NSUserDefaults.standardUserDefaults setBool:!lean.on forKey:@"originalEffects"];
    [NSUserDefaults.standardUserDefaults setBool:meter.on forKey:@"showMiniMeter"];
    steadyLabel.alpha=plan.temporal?1.0:0.45;
    [NSUserDefaults.standardUserDefaults setBool:!steady.on forKey:@"allowJitter"];
    if(choice && plan.spatial)
        hint.text=[NSString stringWithFormat:@"游戏上限 30 帧    ·    插帧目标 60 帧    ·    %dp → %dp → 1512p",plan.height,plan.outHeight];
    else if(choice)
        hint.text=[NSString stringWithFormat:@"游戏上限 30 帧    ·    插帧目标 60 帧    ·    %dp → %dp",plan.height,plan.outHeight];
    else if(plan.spatial)
        hint.text=@"目标 60 帧   ·   772 × 504   →   1544 × 1008   →   2316 × 1512";
    else if(plan.temporal)
        hint.text=[NSString stringWithFormat:@"目标 60 帧    ·    %d × %d   →   %d × %d    ·    MetalFX 时域超分",plan.width,plan.height,plan.outWidth,plan.outHeight];
    else if(plan.nearest)
        hint.text=[NSString stringWithFormat:@"目标 60 帧    ·    %d × %d   →   %d × %d    ·    3 倍整数放大",plan.width,plan.height,plan.width*3,plan.height*3];
    else
        hint.text=[NSString stringWithFormat:@"目标 60 帧    ·    %d × %d 直出    ·    %@",plan.width,plan.height,canFX?@"已关闭超分":@"当前环境不支持 MetalFX"];
    [NSUserDefaults.standardUserDefaults setInteger:realMode forKey:@"renderMode"];
    if(ready && !checking && !started)foot.text=[self helpText];
}
-(NSString*)helpText {
    if(pacing.selectedSegmentIndex==BBFrames1080)return @"时域超分和插帧都输出 1080p，再铺满屏幕。\n上排可调游戏分辨率。快速转镜可能有重影。";
    if(pacing.selectedSegmentIndex==BBFramesHD)return @"在 1512p 插帧。转镜掉帧时可试「双级插帧」的增强档。\n切回「真实帧」可降低操作延迟。";
    if(pacing.selectedSegmentIndex==BBFramesHybrid){
        if(hybridScale.selectedSegmentIndex!=hybridMode)
            return @"当前温度或可用内存限制了高分辨率，暂用 504p 原版模型。\n设备恢复后会重新显示你保存的选择。";
        if(hybridScale.selectedSegmentIndex==BBHybridDetail){
            if(NSProcessInfo.processInfo.thermalState>=NSProcessInfoThermalStateSerious)
                return @"系统热状态较高，可能出现掉帧。建议先让设备降温。\n保留增强 504p、原版模型和 4× 纹理过滤。";
            return lean.on?@"保留原版模型、抗锯齿和 4× 纹理过滤，精简光影特效。\n在 1008p 插帧，快速转镜可能有重影。":
                @"沿用游戏内光影设置，使用 4× 纹理过滤。\n打开「精简特效」仍会保留原版模型和抗锯齿。";
        }
        NSString *line=!lean.on?@"已关闭精简特效。模型细节和光影使用游戏内设置。":
            hybridScale.selectedSegmentIndex==BBHybridClassic?@"简化模型并沿用游戏纹理过滤，保留原来的低负载档。":
            @"保留原版模型和抗锯齿，使用 4× 各向异性过滤。";
        return [NSString stringWithFormat:@"%@\n在 %dp 插帧，再放大到全屏。快速转镜可能有重影。",line,plan.outHeight];
    }
    if(pacing.selectedSegmentIndex>0)return @"实验模式会增加操作延迟，快速转动视角时可能出现重影。\n切回真实帧即可恢复原来的画面模式。";
    NSString *line;
    if(plan.outHeight==756 && plan.temporal)line=@"时域超分到 756p，再放大 2 倍铺满屏幕。";
    else if(plan.nearest)line=@"每个像素放大为 3 × 3，轮廓清晰，也更容易看见锯齿。";
    else if(plan.spatial)line=@"先用 2× 时域超分，再用 1.5× 空域超分。";
    else if(scale.selectedSegmentIndex==BBMiniDouble)line=@"只用 2 倍时域超分，再用普通缩放铺满屏幕。";
    else if(scale.selectedSegmentIndex==BBMiniAuto && plan.tier==1 && plan.outHeight==1008)
        line=@"自动从 2 倍时域超分起步，下次启动时参考实战帧率调整。";
    else if(scale.selectedSegmentIndex==BBMiniAuto)line=@"自动会参考上一局的帧率，在下次启动时调整画质。";
    else if(scale.selectedSegmentIndex==BBMiniQuality)line=@"优先保留远处细节，复杂场景中帧率可能降低。";
    else if(scale.selectedSegmentIndex==BBMiniBalanced)line=@"提高场景分辨率，兼顾远景和运行速度。";
    else line=@"用 MetalFX 一次放大 3 倍，抑制闪烁可减轻高光闪动。";
    NSString *detail=plan.spatial && lean.on?@"保留原版模型和抗锯齿，使用 4× 各向异性过滤。":
        meter.on?@"CPU 为等效核心数，Metal 显示每帧执行时间与时间占比。":
        lean.on?@"已降低远处细节并关闭动态灯影、景深和模糊等特效。":@"游戏内同时按 L3 和 R3 打开设置。";
    return [NSString stringWithFormat:@"%@\n%@",line,detail];
}
-(void)viewDidLayoutSubviews {
    [super viewDidLayoutSubviews];
    CGRect f=UIEdgeInsetsInsetRect(self.view.bounds,self.view.safeAreaInsets);
    CGFloat w=f.size.width,h=f.size.height, factor=MIN(1.15,MIN(w/1000,h/610));
    CGFloat x=f.origin.x+(w-944*factor)/2,y=f.origin.y+(h-532*factor)/2;
    CGFloat px=x+422*factor,l=px+32*factor,r=458*factor;
#define R(a,b,c,d) CGRectMake((a),(y+(b)*factor),(c)*factor,(d)*factor)
    art.frame=R(x+32*factor,0,325,325);
    accent.frame=R(x+32*factor,350,38,2);
    overline.frame=R(x+32*factor,364,336,28);hero.frame=R(x+30*factor,398,342,63);
    subline.frame=R(x+32*factor,473,342,28);
    panel.frame=R(px,0,522,532);
    headline.frame=R(l,24,280,41);refresh.frame=R(l+r-90*factor,19,94,48);
    for(int i=0;i<3;i++){keys[i].frame=R(l,76+44*i,145,35);vals[i].frame=R(l+145*factor,76+44*i,313,35);}
    for(int i=0;i<4;i++)separator[i].frame=R(l,71+44*i,458,0.85);
    render.frame=R(l,210,78,34);
    CGSize knob=steady.intrinsicContentSize;
    UISwitch *toggles[]={lean,meter,steady};
    UILabel *captions[]={leanLabel,meterLabel,steadyLabel};
    for(int i=0;i<3;i++){
        CGFloat right=l+r-(2-i)*129*factor;
        toggles[i].frame=CGRectMake(right-knob.width,y+227*factor-knob.height/2,knob.width,knob.height);
        captions[i].frame=R(right-knob.width-71*factor,210,64,34);
    }
    scale.frame=R(l,249,458,38);hdScale.frame=scale.frame;hybridScale.frame=scale.frame;
    targetLabel.hidden=YES;pacing.frame=R(l,296,458,38);
    hint.frame=R(l,339,458,26);foot.frame=R(l,368,458,62);
    play.frame=R(l,443,458,58);
#undef R
    [self updateSize];
}
-(void)loadLocalCover {
    if (coverTier==2)return;
    UIImage *cover=nil;
    NSInteger quality=0;
    for(NSString *name in @[@"pic1",@"icon0"]){
        NSString *src=path([NSString stringWithFormat:@"game/sce_sys/%@.png",name]);
        UIImage *image=[UIImage imageWithContentsOfFile:src];
        if (!image || !image.CGImage) continue;
        if ([name isEqualToString:@"pic1"]) {
            if(CGImageGetWidth(image.CGImage)!=1920 || CGImageGetHeight(image.CGImage)!=1080)continue;
            quality=2;
        } else {quality=1;}
        cover=image;
        break;
    }
    if (coverTier==quality && art.image) return;
    art.image=cover?:[UIImage imageWithContentsOfFile:bundle(@"Moon.png")];
    coverTier=quality;
    art.accessibilityLabel=cover?@"血源诅咒 · 老猎人版封面":@"血源诅咒";
}
-(void)verify {
    if(checking||started)return;
    [self loadLocalCover];
    checking=YES;refresh.enabled=NO;play.enabled=NO;play.backgroundColor=tint(0x313946);
    foot.text=@"正在核对游戏文件和设备。首次校验请保持前台，可能需要几分钟。";
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),^{
        @autoreleasepool{
          NSDictionary *manifest=readManifest();NSString *a=nil,*b=nil,*c=nil;
          BOOL data=testGame(manifest,&a),lib=testLibrary(manifest,&b),gpu=testMetal(&c);
          BOOL patches=[NSFileManager.defaultManager fileExistsAtPath:bundle(@"patches/Bloodborne.xml")];
          // Only installer-initiated launches request this anonymous receipt.
          NSString *receipt=NSProcessInfo.processInfo.environment[@"BB_INSTALL_RECEIPT"];
          if (receipt.length==32 && ![receipt stringByTrimmingCharactersInSet:
              [NSCharacterSet characterSetWithCharactersInString:@"0123456789abcdef"]].length) {
              NSString *result=[NSString stringWithFormat:@"%@ %@ %@",receipt,
                                  (data&&lib&&gpu&&patches)?@"ok":@"failed",
                                  hexSHA(bundle(@"CheckFiles.json"))?:@"missing"];
              [result writeToFile:path(@"bb-install-check.txt") atomically:YES encoding:NSUTF8StringEncoding error:nil];
          }
          NSString *code=manifest[@"language"]?:@"1";
          fprintf(stderr,"[mini] Game=%d Library=%d Metal=%d Patches=%d freeMiB=%llu\n",data,lib,gpu,patches,(unsigned long long)(os_proc_available_memory()>>20));
          dispatch_async(dispatch_get_main_queue(),^{
            self->language=code;self->checking=NO;self->refresh.enabled=YES;
            self->ready=data&&lib&&gpu&&patches; [self updateSize];
            NSArray *results=@[a,b,(self->canFX&&gpu)?[c stringByAppendingString:@"  ·  MetalFX"]:c];BOOL pass[]={data,lib,gpu};
            for(int i=0;i<3;i++){
               self->vals[i].text=results[i];
               self->vals[i].textColor=tint(pass[i]?0x9fd4c3:0xeaba8e);
            }
            self->play.enabled=self->ready;
            self->play.backgroundColor=tint(self->ready?0xf2c493:0x313946);
#if TARGET_OS_SIMULATOR
            self->foot.text=enabled("BB_PREVIEW_HD_LAYOUT")?[self helpText]:@"模拟器仅检查界面与 Metal。游戏需要在 iPad 上运行。";
#else
            self->foot.text=self->ready?[self helpText]:!patches?@"运行组件不完整，请重新构建。":!lib?@"请先在 Mac 上用自己的 1.09 版游戏生成程序库，再安装到 iPad。":!data?@"传输完游戏资料后轻点「重新检查」。":@"暂时无法使用图形设备，请重开应用。";
#endif
          });
        }
    });
}
-(void)start {
#if !TARGET_OS_SIMULATOR
    if(!ready||started||checking)return;
    [self updateSize];
    started=YES;hdScale.enabled=NO;hybridScale.enabled=NO;pacing.enabled=NO;steady.enabled=NO;meter.enabled=NO;lean.enabled=NO;play.enabled=NO;refresh.enabled=NO;scale.enabled=NO;
    [play setTitle:@"准备启动…" forState:UIControlStateDisabled];
    NSString *cfg=path(lean.on?@"bbport-performance.ini":@"bbport.ini");
    setenv("BB_CONFIG",cfg.fileSystemRepresentation,1);
    const int choice=(int)pacing.selectedSegmentIndex;
    const BOOL enhanced=bbEnhancedHybrid(plan,choice,(int)hybridScale.selectedSegmentIndex);
    setenv("BB_MINI_HYBRID_DETAIL",enhanced?"1":"0",1);
    if(lean.on || enhanced)setenv("BB_ANISO",bbSceneFilter(choice,enhanced),1);
    bbDrawPolicy(plan,choice,(int)hybridScale.selectedSegmentIndex,lean.on);
    const char *effects=bbSceneEffects(choice,enhanced,lean.on);
    NSString *previous=[NSString stringWithContentsOfFile:cfg encoding:NSUTF8StringEncoding error:nil];
    if(lean.on && !previous)
        previous=[NSString stringWithContentsOfFile:path(@"bbport.ini") encoding:NSUTF8StringEncoding error:nil];
    NSMutableString *ini=[NSMutableString new];
    for(NSString *line in [previous componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet]){
        if(effects && ([line hasPrefix:@"model_lod="] || [line hasPrefix:@"effect_"]))continue;
        if(meter.on && [line hasPrefix:@"show_fps="])continue;
        if(!line.length||[line hasPrefix:@"output_res="]||[line hasPrefix:@"aspect_ratio="]||[line hasPrefix:@"upscaler="]||[line hasPrefix:@"preset="]||[line hasPrefix:@"live_resolution="]||[line hasPrefix:@"mouse_look="]||[line hasPrefix:@"fps_position="])continue;
        [ini appendFormat:@"%@\n",line];
    }
    if(effects)[ini appendString:effectPreset(effects)];
    if(![ini containsString:@"show_fps="])[ini appendString:@"show_fps=1\n"];
    if(![ini containsString:@"fps_size="])[ini appendString:@"fps_size=small\n"];
    [ini appendFormat:@"upscaler=%@\npreset=%d\nlive_resolution=0\nfps_position=bottom_right\nmouse_look=0\naspect_ratio=auto\noutput_res=%dx%d\n",plan.temporal?@"metalfx":@"off",plan.preset,plan.outWidth,plan.outHeight];
    NSError *error=nil;
    if(![ini writeToFile:cfg atomically:YES encoding:NSUTF8StringEncoding error:&error]){
        foot.text=error.localizedDescription;[play setTitle:@"开始游戏" forState:UIControlStateDisabled];
        started=NO;play.enabled=YES;refresh.enabled=YES;[self updateSize];return;
    }
    setenv("BB_LANGUAGE",language.UTF8String,1);setenv("BB_UI_LANGUAGE","zh-CN",1);
    setenv("BB_MENU_FONT",bundle(@"Typography/MenuHan.ttf").fileSystemRepresentation,1);
    setenv("BB_DATA_DIR",docs().fileSystemRepresentation,1);
    setenv("BB_GAME_DIR",path(@"game").fileSystemRepresentation,1);
    setenv("BB_JITTER",(steady.on || !plan.temporal)?"0":"1",1);
    setenv("BB_MINI_METER",meter.on?"1":"0",1);
    fprintf(stderr,"BB Mini: projection jitter %s, spatial %d, panel scale %s\n",
            getenv("BB_JITTER"),(int)plan.spatial,plan.nearest?"nearest":"filtered");
    setenv("BB_FULLSCREEN","1",1);setenv("BB_NATIVE_MOUSE","0",1);setenv("BB_CURSOR","0",1);
    setenv("BB_JIT","0",1);setenv("BB_ONLINE","0",1);
    [NSUserDefaults.standardUserDefaults setBool:scale.selectedSegmentIndex==BBMiniAuto forKey:@"wasAuto"];
    if(scale.selectedSegmentIndex==BBMiniAuto)
        [NSUserDefaults.standardUserDefaults setInteger:plan.tier forKey:@"lastAutoTier"];
    bbSetGraphics(plan);
    bbChooseFrames(plan,canInterpolate,(int)pacing.selectedSegmentIndex);
    setenv("BB_METAL_ARCHIVE","0",1);setenv("BB_IOS_PREPARE","1",1);
    setenv("BB_PATCHES_XML",bundle(@"patches/Bloodborne.xml").fileSystemRepresentation,1);
    setenv("BB_PRESENT_MODE","Fifo",1);
    setenv("BB_BUTTON_PROMPTS","0",1);
    UIApplication.sharedApplication.idleTimerDisabled=YES;
    dispatch_async(dispatch_get_main_queue(),^{bb_ios_start_game(docs().fileSystemRepresentation);});
#endif
}
@end
@interface MiniScene : UIResponder <UIWindowSceneDelegate>
@property(nonatomic,strong) UIWindow *window;
@end
@implementation MiniScene
-(void)scene:(UIScene*)scene willConnectToSession:(UISceneSession*)session options:(UISceneConnectionOptions*)options{
    self.window=[[UIWindow alloc]initWithWindowScene:(UIWindowScene*)scene];
    self.window.rootViewController=[MiniHome new];[self.window makeKeyAndVisible];
}
@end
@interface MiniDelegate : UIResponder <UIApplicationDelegate>
@end
@implementation MiniDelegate
@end
int main(int argc,char **argv) { @autoreleasepool {return UIApplicationMain(argc,argv,nil,NSStringFromClass(MiniDelegate.class));} }
