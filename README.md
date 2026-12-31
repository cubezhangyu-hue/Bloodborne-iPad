<p align="center"><img src="mini/Moon.png" alt="原创的月夜尖塔图标" width="116" height="116"></p>

# Bloodborne-iPad

[English](README.en.md) · **[在电脑上下载源码 ZIP](https://github.com/cubezhangyu-hue/Bloodborne-iPad/archive/refs/heads/main.zip)** · [Mac 编译与安装](docs/BUILD.zh-CN.md) · [Windows 指南](docs/WINDOWS.md) · [画质与实测](docs/PLAY.md) · [来源和许可](NOTICE.md)

一个非官方、实验性的《血源诅咒》iPadOS 离线适配项目。用 Apple 芯片 Mac 将自己持有的游戏程序静态重编译为 ARM64 模块，在 iPad 上用 Metal 渲染。含中文启动页、手柄位置校正、MetalFX 超分和可选插帧。基于 [bloodborne-ios](https://github.com/bloodborne-native/bloodborne-ios) 与 [bloodborne-runtime](https://github.com/bloodborne-native/bloodborne-runtime) 的工作。

**本仓库只提供适配源码、构建脚本、测试和有许可的界面资源。** 请自行准备有权使用、可直接读取且已合并 1.09 更新的 PS4 版 **CUSA03023** 目录。没有提供游戏本体、密钥、官方图片、存档、预编译游戏模块或可直接安装的 IPA。其他版本暂未支持。

## 在电脑上开始

### 一句话交给 Agent

在 Mac 或 Windows 电脑上打开能操作本机终端的编程 Agent，复制下面这句话给它。Agent 会自行下载源码，无需先下载 ZIP。

```text
请在这台电脑上安装 https://github.com/cubezhangyu-hue/Bloodborne-iPad ，先读 AGENTS.md 并按系统完成自检和准备，只用我自备的游戏目录，Windows 如需编译就接入我指定的 Mac，签名和安装到 iPad 前先向我确认，禁止上传游戏、存档和凭据。
```

### 手动下载

在仓库首页点绿色 **Code → Download ZIP**，解压后打开含 `bb.py` 的文件夹。也可以用下方的 Git 命令获取源码。Windows 远程编译需要 Git 克隆。

要安装到 iPad，请将 iPad 连接到负责签名的 Apple 芯片 Mac，在这台 Mac 上用 Xcode 完成编译和签名。请准备好自己的游戏目录和手柄，Apple 账号只在本机 Xcode 中登录。

## 选一条路线

| 你手边的设备 | 可以完成的步骤 | 指南 |
| --- | --- | --- |
| Apple 芯片 Mac | 准备依赖、启动页模拟器、ARM64 编译、开发签名和首次安装 | [中文教程](docs/BUILD.zh-CN.md) |
| Windows | 获取源码、离线检查游戏目录、为 Mac 预下载并校验依赖 | [PowerShell 步骤](docs/WINDOWS.md) |
| Windows 和已配对的 Mac | 通过已有 SSH 连接让 Mac 编译，iPad 连接 Mac | [远程编译](docs/WINDOWS.md) |
| 只有 iPad | 可运行本人在 Mac 上构建、签名和安装的 App | [设备要求](docs/BUILD.zh-CN.md) |

此项目的编译工具链需要 [Xcode 和 iOS SDK](https://developer.apple.com/support/xcode/)。Windows 端不生成或签名 iPad App。项目没有提供 Windows 或 macOS 桌面游玩模式。

## 先试启动页

在已安装完整 Xcode、Python 3.11+、CMake 3.25+、Ninja 和 pkg-config 的 Apple 芯片 Mac 上，执行以下命令即可检查源码和编译模拟器启动页。这里无需游戏和签名。

```sh
git clone https://github.com/cubezhangyu-hue/Bloodborne-iPad.git
cd Bloodborne-iPad
python3 bb.py doctor
python3 bb.py selftest
python3 bb.py setup
python3 bb.py simulator
```

首次 `setup` 校验 [23 个固定依赖](sources.lock.json)，写入仓库旁的 `BB-iPad.local`。将这个私人构建目录留在版本控制和云同步之外。`simulator` 会打印 App 路径，启动方法见[编译教程](docs/BUILD.zh-CN.md)。

## 第一次玩

- 以 2316 × 1512 的 iPad mini 为主要调校目标。可先选 **双级插帧 → 增强 504p**。它从 772 × 504 时域重建到 1544 × 1008，在这个尺寸生成中间帧，再空域放大到 2316 × 1512。保留原版模型细节和 4× 纹理过滤。
- 优先操作响应时选 **真实帧**。显示 60 FPS 可能包含中间帧。转镜、战斗、发热、内存压力和首次编译着色器都会影响流畅度。其他屏幕与不支持相应 MetalFX 功能的设备可能回退。
- 同时按下 **L3 + R3** 可调出运行菜单。先用游戏内的「结束游戏」返回标题，等写入完成后再关闭 App。更多信息见[画质与操作](docs/PLAY.md)。

## 工程与许可

[Agent 操作边界](AGENTS.md) · [英文教程](docs/BUILD.en.md) · [贡献](CONTRIBUTING.md) · [隐私](SECURITY.md) · [GPL-3.0-or-later](LICENSE)

代码修改以 GPL-3.0-or-later 提供。字体、上游组件和商标的权利归各自权利人。项目与 Sony Interactive Entertainment、FromSoftware 及上游项目方无隶属或背书关系。请勿在 Issue、PR 或发布附件中上传游戏资料或个人构建产物。
