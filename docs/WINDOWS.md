# Windows 和 Mac 协作 / Windows and Mac builds

[中文首页](../README.md) · [English home](../README.en.md) · [Mac 中文](BUILD.zh-CN.md) · [Mac English](BUILD.en.md)

## 中文

在 Windows 的 PowerShell 中可以完成源码安装、检查游戏目录和预下载依赖。实际编译、签名和安装由 Apple 芯片 Mac 上的 [Xcode](https://developer.apple.com/support/xcode/) 完成。iPad 连接的是 Mac。没有 Mac 时可以先完成步骤一和二。无需在 Windows 上配置 Apple 证书。

### 一、准备 Windows 电脑

从官方渠道安装 [Git for Windows](https://git-scm.com/download/win) 与 [Python 3.11+](https://www.python.org/downloads/windows/)。在 PowerShell 打开一个不受云同步的本地目录。以下均使用 Python 启动器 `py -3`。如果电脑只有 `python`，先确认它是 3.11 或更新版本，再替换命令前缀。

```powershell
git clone https://github.com/cubezhangyu-hue/Bloodborne-iPad.git
Set-Location .\Bloodborne-iPad
git rev-parse HEAD
py -3 --version
py -3 bb.py doctor
py -3 bb.py setup
```

Windows 上的 `setup` 会核对依赖清单并运行离线自测。有自己的目录时，再替换下一条命令中的示例路径。此步只检查结构、版本和大小，不修改原件，不把路径发送给远程 Mac。

```powershell
py -3 bb.py check --game 'D:\Games\CUSA03023'
```

### 二、可选的离线交接

如果下载依赖在 Windows 更方便，使用内置或已安装的 `curl.exe`。指定一个独立空目录。

```powershell
Get-Command curl.exe
py -3 bb.py prefetch --to 'D:\bb-archives'
```

只需把 `bb-archives` 里的 23 个按摘要命名的开源依赖包复制到 Mac 上的独立文件夹。不要混入游戏或签名资料。在 Mac 上克隆同一版本，进入仓库执行下列命令。将示例目录改为 Mac 实际路径。

```sh
python3 bb.py setup --archives "/path/to/bb-archives"
```

Mac 在解包前会重新核验摘要。离线依赖包不含 Xcode、系统工具、游戏文件或 Apple 签名。之后可直接在 Mac 按[中文教程](BUILD.zh-CN.md)继续。

### 三、可选的 SSH 远程编译

使用自己管理并已建立信任的 Mac。Windows 只需 [OpenSSH Client](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_install_firstuse)。示例中 `build-mac` 是已配置好身份认证、已核实主机指纹的 SSH 别名。无需在 Windows 上开 SSH 服务。请勿关闭主机密钥检查，禁止把私钥放进仓库。

- 两台电脑各有独立的 Git 克隆。在两端运行 `git rev-parse HEAD`，输出应一致。Mac 的 `git status --short` 应为空。下载的 ZIP 不能用于此模式。
- 在 Mac 按[中文教程](BUILD.zh-CN.md)配置工具和本地文件。下方两个路径都必须是 **Mac 上的绝对路径**。远程命令只传工作路径和操作参数，不传 Windows 文件。Mac 上的目录必须已经合法可用。
- 连接先执行只读 `doctor`。它会核对版本、要求非交互认证并关闭 SSH 代理转发。SSH 远程输出可能包含 Mac 的本地路径，请仅在受信任的本机终端查看。

```powershell
$Mac = 'build-mac'
$Repo = '/path/to/Bloodborne-iPad'
$Game = '/path/to/CUSA03023'
py -3 bb.py remote --host $Mac --repo $Repo -- doctor
py -3 bb.py remote --host $Mac --repo $Repo -- setup
py -3 bb.py remote --host $Mac --repo $Repo -- check --game $Game
py -3 bb.py remote --host $Mac --repo $Repo -- build --game $Game -j 3
```

生成物保留在 Mac。首次签名、授权和设备安装建议在 Mac 本机按[第 5 步](BUILD.zh-CN.md)完成。SSH 认证失败、钥匙串锁定或 Mac 需要交互时，在 Mac 本机继续。远程命令不会建立新的系统账号、复制密钥或自动打开远程登录。

## English

Windows supports source checkout, offline checks and verified prefetch. This project uses [Xcode](https://developer.apple.com/support/xcode/) on an Apple silicon Mac to build, sign and install. Connect the iPad to the Mac. You can complete the first two sections above without access to a Mac.

1. Install [Git for Windows](https://git-scm.com/download/win) and [Python 3.11+](https://www.python.org/downloads/windows/). Use the first PowerShell block to clone into a local directory outside cloud sync, check the Python version and run `doctor` and `setup`. If `py -3` is unavailable, use a verified Python 3.11+ interpreter. Windows setup runs offline tests. Replace the Windows path in `check --game` with your own folder. This is a read-only structure and version check.
2. Optional offline handoff uses the `prefetch` block and curl. Copy only the 23 verified, digest-named dependency archives to a separate Mac directory. Run the `setup --archives` block in an identical Mac checkout with the actual Mac path. It rechecks the hashes. The archives exclude Apple software, signing data and game materials. Continue with the [Mac guide](BUILD.en.md).
3. Optional remote builds use an existing trusted SSH alias and [OpenSSH Client](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_install_firstuse) on Windows. You do not need an SSH server on Windows. Verify host keys independently. Use matching Git commits on both computers and a clean checkout on the Mac. ZIP downloads cannot supply the revision check. Run `git rev-parse HEAD` on both hosts and `git status --short` on the Mac.
4. In the final PowerShell block, replace `build-mac` and both paths. They refer to a trusted Mac with the tools and input folder already available there. Start with `doctor`. The wrapper requires noninteractive authentication, verifies the revision and disables agent forwarding. Commands send arguments and paths to the Mac. They do not upload Windows files. Remote output may include private Mac paths.
5. The app stays on the Mac. Complete initial signing, approval and installation locally using the [Mac instructions](BUILD.en.md). If SSH cannot authenticate or the login keychain needs interaction, continue at the Mac. The wrapper never creates accounts, copies private keys or enables remote login.

**验证范围 / Validation scope** · 已在 Mac 验证依赖导入、离线检查及远程命令参数处理。未在 Windows 真机或跨机 SSH 环境完成端到端验收。The cache import, offline logic and remote command construction have been checked on macOS. A physical Windows host and a cross-machine SSH build remain unverified.
