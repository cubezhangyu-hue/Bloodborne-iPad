# 在 Mac 上编译和安装

[中文首页](../README.md) · [English](BUILD.en.md) · [Windows](WINDOWS.md) · [使用说明](PLAY.md)

## 先确认需要什么

| 阶段 | 条件 |
| --- | --- |
| 查看源码、离线检查 | Git 和 Python 3.11 或更高版本 |
| 编译 | Apple 芯片 Mac，原生 arm64 终端，完整 Xcode 和 iOS 26 或更高版本 SDK。准备 CMake 3.25+、Ninja、pkg-config。测试 Metal 着色器需要 Xcode 的 Metal Toolchain |
| 编译启动页 | 不需要游戏。若要实际打开，需在 Xcode 的 Settings → Components 中安装 iOS Simulator 运行时 |
| 编译个人版 | 已合法取得的 PS4 版 CUSA03023 可读目录，已合并 1.09 补丁。保留一份独立备份 |
| 安装 | 支持 iPadOS 26 或更新系统的 iPad、手柄、可用的数据线、已配对的 Mac 与可用于此设备的 Apple 开发签名。建议先准备至少 40 GB 的 iPad 可用空间 |

主调校设备的屏幕为 2316 × 1512。部署目标为 iPadOS 26，其他芯片、屏幕和内存配置未逐一验证。构建会请求 [Increased Memory Limit](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.kernel.increased-memory-limit)。系统、签名和可用内存仍会影响能否启动。不要为此项目预先购买证书。先在 Xcode 中确认自己的开发团队支持所需能力。

实测输入目录约 31.38 GB。建议 Mac 另留至少 20 GB 作临时构建空间，Xcode 和模拟器另计。默认并行数为 3，内存紧张时改用 `-j 1` 或 `-j 2`。不要把构建目录放到同步盘、共享 Git 仓库或游戏目录中。

## 1. 准备工具

先安装 [Xcode](https://developer.apple.com/support/xcode/)，手动打开一次，按提示安装组件。仅有 Command Line Tools 无法生成 iPad App。以下示例假定 Xcode 位于默认位置。如果已经安装 Homebrew，可补齐缺少的工具。

```sh
brew install python cmake ninja pkgconf
export DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer"
uname -m
python3 --version
xcodebuild -version
xcrun --sdk iphoneos --show-sdk-version
xcrun --sdk iphoneos --find metal
```

`uname -m` 应显示 `arm64`。缺 Metal 编译器时，在 Xcode → Settings → Components 安装 Metal Toolchain。全程使用同一终端窗口，确保环境变量一致。

## 2. 获取源码和依赖

在 Mac 上选择不受云同步的普通工作目录。使用 Git 时只需克隆一次。若已通过 **Code → Download ZIP** [下载源码](https://github.com/cubezhangyu-hue/Bloodborne-iPad/archive/refs/heads/main.zip)，解压后在含 `bb.py` 的目录打开终端，从 `python3 bb.py doctor` 开始执行。通过 Windows 远程编译时两端都要用 Git 克隆。

```sh
git clone https://github.com/cubezhangyu-hue/Bloodborne-iPad.git
cd Bloodborne-iPad
git rev-parse --short HEAD
python3 bb.py doctor
python3 bb.py selftest
python3 bb.py setup
```

`doctor` 会列出平台、Xcode、SDK 和构建磁盘可用空间。`selftest` 只用合成数据。首次 `setup` 下载 [sources.lock.json](../sources.lock.json) 中列出的 23 份源码，逐份检查 SHA-256 后解包，应用 [运行库补丁](../patches/runtime-next.patch)。无需 GitHub 登录。手边若已有 Windows 端预下载的依赖，可改用 `python3 bb.py setup --archives "/path/to/bb-archives"`。

默认目录是源码旁的 `BB-iPad.local`，仅当前用户可访问。若上级路径含空格、属于另一个 Git 仓库或不够私密，请在第一次 `setup` 前设置 `export BB_WORK="$HOME/BB-iPad.local"`。选择一个全新、无空格、位于本机磁盘的目录。后续步骤始终使用同一个 `BB_WORK`。脚本会拒绝复用无关目录和同时运行的构建。

## 3. 先验证启动页和运行库

```sh
python3 bb.py simulator
python3 bb.py native -j 3
python3 bb.py test -j 3
```

- `simulator` 打印 `BBMini.app` 的路径。打开 Xcode → Open Developer Tool → Simulator，选一台 iPad，拖入该 App 并打开。应看到原创月夜图标和「启动检查」。未提供游戏时「开始游戏」置灰。模拟器只验证界面和 Metal 探测。
- `native` 编译主机工具和 iPad ARM64 支持库。`test` 包含 `native`，随后检查手柄位置、画质策略、同步、调用约定和 Metal 等。急于编译个人版时可跳过本节，`build` 会构建依赖。
- 终端显示 `Pinned source workspace ready` 仅代表源码准备完成。

## 4. 验证自己的游戏并编译

设置 `GAME` 指向包含下列文件的目录。可以包含空格，请保留引号。目录中不要混入补丁包、存档、说明文档或链接。这里不处理加密镜像，不提供获取或解密游戏的步骤。

```text
CUSA03023/
  eboot.bin
  sce_sys/param.sfo
  sce_module/libc.prx
  sce_module/libSceFios2.prx
  dvdroot_ps4/
    shader/
    ...
```

```sh
GAME="/path/to/CUSA03023"
python3 bb.py check --game "$GAME"
python3 bb.py build --game "$GAME" -j 3
```

`check` 只读取目录、大小、版本和基本结构。`build` 还会调用上游检查工具、生成逐文件摘要、静态重编译本地模块并检查目标平台。脚本只支持已验证的程序布局。版本号相同仍有可能因核心文件不同而失败。不要跳过校验。第一次编译有 358 个编译单元，个别单元耗时较长。相同输入、编译器和参数可以复用已经完成的目标文件。

终端输出 `Local unsigned build ready` 后可看到私有 App 路径。这个产物含有从本人游戏生成的代码，不能直接安装，不应分享。保留原目录，后续签名和传输仍需要它。

## 5. 本机签名和首次安装

1. 在 Xcode → Settings → Accounts 登录自己的 Apple 账号，选择开发团队。只在本机输入凭据。通过数据线连接 iPad，确认信任，在 Xcode 的 Devices and Simulators 中完成配对。若系统要求，请由本人按 [Apple 的 Developer Mode 指南](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device) 操作。
2. 在同一终端设置本人的 Team ID，执行 `sign`。以下占位符必须替换。自动签名会允许 Xcode 向 Apple 创建或更新开发配置。App 的标识为 `local.bbipad.source.你的团队ID`，显示名为 `BB iPad`。如已有这个标识的 App，请先读本页最后一节。
3. 查找 iPad 的唯一标识。仅在本机填写，不要把完整输出发到聊天、Issue 或远程日志。

```sh
export BB_TEAM="YOUR_TEAM_ID"
python3 bb.py sign --game "$GAME" -j 3
xcrun devicectl list devices
DEVICE="YOUR_IPAD_IDENTIFIER"
```

只想生成签名 App 时到此为止。如果已确认设备、供电和可用空间，并同意首次安装和复制约 31 GB 数据，继续执行下列命令。`install` 会按需再次构建和签名，可直接跳过单独的 `sign`。

```sh
python3 bb.py install --game "$GAME" --device "$DEVICE" --confirm -j 3
```

- 全程保持 iPad 解锁和连接。首次安装先检查设备类型及 App 标识，随后分批写入 `Documents/game`。请勿在拷贝中途打开游戏。传输完成后脚本会打开启动页。保持前台，等待逐文件校验和 Metal 检查。
- 只有收到与这次请求匹配的校验结果，脚本才会提示 `Installed`。设备安装、校验成功和实际进入游戏是三个不同阶段。脚本不会自动开始游戏。
- [Apple 的运行与签名说明](https://developer.apple.com/documentation/xcode/running-your-app-in-simulator-or-on-a-device) 可用于排查信任、团队、设备注册和描述文件问题。

## 6. 中断、更新和存档

| 情况 | 处理 |
| --- | --- |
| 免费开发签名 App 名额已满 | 即使编译、签名通过且磁盘空间足够，iPad 仍可能拒绝新增 App。保留已有应用和存档。有可用名额后重试第 5 节的首次安装命令。尚未开始传输时不用 `--resume` |
| 首次传输中断 | 保留同一工作目录、设备、团队和游戏文件。在 iPad 未进入游戏的情况下重试下列命令。只允许补传缺少的文件 |
| 目录有额外文件、残缺文件或校验失败 | 脚本会停止。先保留现场并核查来源，切勿强制覆盖或删除 App |
| 设备已有同标识 App、续签或升级 | 本版安装器只做首次安装和对应的中断续传。它会拒绝覆盖。先在游戏里存档并返回标题，在 Finder 的「文件」中备份该 App 的 `user` 目录，核对 `user/savedata` 和文件大小。保留旧版和备份，待自行确认升级方法 |
| 证书、能力或 SDK 错误 | 回到 Xcode 确认账号、签名团队、配对与组件。不要关闭签名或系统安全检查 |
| 构建崩溃或 Mac 内存不足 | 关闭其他大型编译，使用 `-j 1` 重试。更换工具链或源码后遇到旧缓存冲突，可指定全新的 `BB_WORK` |
| 进入游戏后出现停顿或重影 | 见[画质与操作](PLAY.md)。画质与帧率模式在启动前选择 |

```sh
python3 bb.py install --game "$GAME" --device "$DEVICE" --confirm --resume -j 3
```

所有游戏目录、生成代码、App、签名资料、存档、设备标识和含绝对路径的原始日志均应保持私密。遇到问题可参阅[隐私和反馈指南](../SECURITY.md)。
