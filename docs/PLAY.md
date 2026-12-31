# 画质、手柄与实测 / Graphics, controller and measurements

[中文](../README.md) · [English](../README.en.md) · [使用的画质策略 / Graphics policy](../mini/GraphicsPolicy.h)

## 先选下排，再看上排 / Start with the lower row

启动页为中文。先在下排选帧率模式。上排会随之切换可用的内部渲染分辨率。看下方的分辨率提示确认实际方案。切换模式需在启动游戏前完成。以下尺寸以 2316 × 1512 屏幕且设备支持所需 MetalFX 功能为前提。

The launcher is in Chinese. Select the frame mode on the lower row first. The upper row then shows the applicable internal resolutions. Check the size readout before starting. These examples assume a 2316 × 1512 display and the necessary MetalFX features.

| 下排 / Frame mode | 上排 / Scene | 实际路径 / Pixel path | 建议 / Use |
| --- | --- | --- | --- |
| 双级插帧 | 增强 504p | 772 × 504 → 1544 × 1008 → 2316 × 1512 | 首选起点，原模型、4× 过滤 / Starting point with original model detail and 4× filtering |
| 双级插帧 | 增强 630p | 966 × 630 → 1544 × 1008 → 2316 × 1512 | 有余量再试 / Try when there is headroom |
| 双级插帧 | 增强 756p | 1158 × 756 → 1544 × 1008 → 2316 × 1512 | 内部细节较高 / More source detail |
| 插帧 1512p | 精细 888p | 1360 × 888 → 2316 × 1512 | 直接重建至面板大小 / Direct reconstruction to panel size |
| 插帧 1512p | 均衡 756p | 1158 × 756 → 2316 × 1512 | 直接 2× / Direct 2× |
| 真实帧 | 3× 超分 | 772 × 504 → 2316 × 1512 | 关闭插帧，优先响应 / No generated frames, prioritizes response |

**双级插帧** 在 1008p 进行时域重建和插帧，再空域放大至 1512p。**插帧 1512p** 则在 1512p 插帧。插帧模式把游戏帧率上限设为 30，目标显示帧率为 60。生成的中间帧不推进游戏模拟，也不会把输入采样变成真实 60 帧。真实帧不稳时，快速转镜更容易看见不均匀感或重影。

**Two-stage mode** reconstructs temporally and interpolates at 1008p, then scales spatially to 1512p. **1512p interpolation** generates intermediate frames at 1512p. When active, interpolation caps the game at 30 FPS and targets 60 displayed FPS. Generated frames do not advance the simulation. Irregular real-frame intervals can make pacing issues or ghosting more visible during camera turns.

- 「精简特效」会调整部分光影和后处理。「双级插帧 → 增强 504p」即使精简特效也保留原模型与 4× 过滤。想保留更多特效可以关闭此项。「抑制闪烁」会停用投影抖动，灯火边缘可能更稳，细边抗锯齿效果也可能改变。
- 精简特效 reduces some lighting and post effects. Enhanced 504p keeps the original model level and 4× filtering with this option enabled. Turn it off for fuller effects. 抑制闪烁 disables projection jitter, which may stabilize highlights and change edge smoothing.
- 系统热状态、可用内存、屏幕尺寸和 [MetalFX 支持](https://developer.apple.com/documentation/metalfx) 会限制可选档位。以启动页实际显示为准。 / Temperature, memory, screen geometry and hardware support can restrict choices or trigger fallbacks.

## 手柄与退出 / Controller and safe exit

同时按下 **L3 + R3** 打开运行菜单。在「实体手柄」里用方向键左右切换校正，观察「按键测试」。按实际位置核对下表。部分手柄在不同连接模式下会上报不同的键位。

Press **L3 + R3** together to open the runtime menu. Use left or right on the D-pad under 实体手柄 (physical controller) to change the correction. Watch 按键测试 (button test). The same controller may report different positions in different connection modes.

| 位置 / Position | Xbox | 游戏提示 / Game prompt |
| --- | --- | --- |
| 下 / South | A | × |
| 右 / East | B | ○ |
| 左 / West | X | □ |
| 上 / North | Y | △ |

校正选项有自动、标准、互换 A/B、互换 X/Y 和两组互换。对上报为 `GameSir-X5 Lite_S` 的模式，自动档会互换两组。其他设备默认按 SDL 位置。/ Options are Auto, Standard, Swap A/B, Swap X/Y and Swap Both. Auto swaps both pairs for the reported `GameSir-X5 Lite_S` mode and uses SDL positions otherwise.

**安全退出** 用游戏自己的系统菜单选择「结束游戏」，回到标题并等写入完成，再关闭 App。不要在存档提示出现时强行结束进程。/ **Safe exit** Use Quit Game in the game's own system menu. Wait for the title screen and save completion before closing the app.

## 开发阶段的实测 / Development measurements

下列数据来自启用本地性能配置的 0.11 开发版和一台 iPad mini，使用双级插帧、增强 504p。公开源码不含私人性能配置文件。公开构建的真机帧率仍需复测。表中是选定窗口内每秒实际呈现的帧数均值，真实列只计游戏帧，显示列包含生成帧。最低值是最差一秒的真实帧数。

These are historical measurements from a locally profiled 0.11 development build on one iPad mini, using enhanced 504p and two-stage interpolation. The public source excludes private profile data. Device performance of the public build remains unverified. Averages count presented frames per second over each window. The real column excludes generated frames. The minimum is the lowest one-second real count.

| 场景 / Scene | 供电 / Power | 采样 / Window | 真实 / Real | 显示 / Display | 最低 / Min |
| --- | --- | ---: | ---: | ---: | ---: |
| 拱门高负载视角 / Archway, mostly fixed view | 未充电 / Battery | 1,800 s | 29.99 | 59.98 | 28 |
| 亚楠中心跑动与接敌 / Central Yharnam run, mixed activity | 充电 / Charging | 1,800 s | 29.94 | 58.84 | 11 |
| 第 30 分钟火堆附近两段交手 / Two encounters after warm-up | 充电 / Charging | 28 s | 29.54 | 59.07 | 25 |
| 连续开局后反复转镜 / Repeated turns after consecutive runs | 充电 / Charging | 600 s | 25.91 | 51.82 | 23 |

两段交手取自另一轮测试的 29:09–29:17 与 29:21–29:41，合计 28 秒。半小时混合测试包含等待和移动。这些场景与供电条件不同，不能据此推断掉帧完全由发热造成。模型、特效、初次编译着色器和渲染兼容性可能带来局部异常。保存后重启仍可复现时，可按[隐私说明](../SECURITY.md)反馈。

The encounters come from a separate run at 29:09–29:17 and 29:21–29:41, 28 seconds total. The half-hour mixed run includes waits and movement. These workloads and power states differ, so the table does not isolate thermal effects. Visual anomalies, shader stutter and intermittent frame drops remain possible. For reproducible problems see [safe reporting](../SECURITY.md).
