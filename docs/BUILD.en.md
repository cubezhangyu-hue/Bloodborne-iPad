# Build and install from a Mac

[English home](../README.en.md) · [中文](BUILD.zh-CN.md) · [Windows](WINDOWS.md) · [Controls and settings](PLAY.md)

## Requirements

| Stage | What you need |
| --- | --- |
| Source checkout and offline checks | Git and Python 3.11 or later |
| Compilation | An Apple silicon Mac running an arm64 shell, full Xcode with the iOS 26 SDK or later, CMake 3.25+, Ninja and pkg-config. The shader tests require Xcode's Metal Toolchain |
| Simulator launcher | No game required. Install an iOS Simulator runtime under Xcode → Settings → Components to open the launcher |
| Personal build | A lawfully obtained, readable PS4 CUSA03023 directory with update 1.09 merged. Keep an independent backup |
| Install | An iPad running iPadOS 26 or later, a controller, a data cable, a paired Mac and working Apple development signing for this device. Start with at least 40 GB free on iPad if possible |

The main tuning target has a 2316 × 1512 display. The deployment target is iPadOS 26. Other chips, screens and memory configurations have limited coverage. The build requests [Increased Memory Limit](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.kernel.increased-memory-limit). Available memory, signing and OS support can still prevent launch. Check your team's capabilities in Xcode before spending money on anything.

The input used in development was about 31.38 GB. Allow at least 20 GB of additional Mac scratch space as a practical starting point, plus Xcode and simulators. The default parallelism is three jobs. Use `-j 1` or `-j 2` under memory pressure. Keep private build files outside cloud sync, shared repositories and the input tree.

## 1. Prepare the tools

Install [Xcode](https://developer.apple.com/support/xcode/), open it and finish component setup. Command Line Tools alone cannot generate the iPad app. The example assumes Xcode is in its default location. If you already use Homebrew you can install the missing command-line packages with the first command. Use the same terminal window for all steps.

```sh
brew install python cmake ninja pkgconf
export DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer"
uname -m
python3 --version
xcodebuild -version
xcrun --sdk iphoneos --show-sdk-version
xcrun --sdk iphoneos --find metal
```

Expect `arm64` from `uname -m`. If Metal is missing, add Metal Toolchain in Xcode → Settings → Components.

## 2. Get the source and dependencies

On your Mac, choose a directory outside cloud sync. Clone once if using Git. If you used **Code → Download ZIP** to [download the source](https://github.com/cubezhangyu-hue/Bloodborne-iPad/archive/refs/heads/main.zip), extract it, open Terminal in the folder containing `bb.py` and start with `python3 bb.py doctor`. For remote builds from Windows, clone with Git on both computers.

```sh
git clone https://github.com/cubezhangyu-hue/Bloodborne-iPad.git
cd Bloodborne-iPad
git rev-parse --short HEAD
python3 bb.py doctor
python3 bb.py selftest
python3 bb.py setup
```

`doctor` reports the platform, Xcode, SDK and available build space. `selftest` uses synthetic data. On the first `setup`, the tools download the 23 archives in [sources.lock.json](../sources.lock.json), verify their SHA-256 hashes before extracting and apply the [runtime patch](../patches/runtime-next.patch). GitHub login is unnecessary. If you already have the archives from Windows, use `python3 bb.py setup --archives "/path/to/bb-archives"` instead.

The default private workspace is `BB-iPad.local` beside the checkout. If the parent path has whitespace, lies inside another Git tree or is unsuitable for private files, set `export BB_WORK="$HOME/BB-iPad.local"` before setup. Use a fresh local directory without spaces. Keep the same `BB_WORK` for later commands. The tools reject unrelated directories, nonprivate permissions and concurrent builds in the same workspace.

## 3. Try the launcher and runtime tests

```sh
python3 bb.py simulator
python3 bb.py native -j 3
python3 bb.py test -j 3
```

- `simulator` prints the path to `BBMini.app`. Use Xcode → Open Developer Tool → Simulator, choose an iPad and drag in that app. Open it to see the original moon artwork and the launch checks (启动检查). Start Game (开始游戏) remains disabled. The simulator covers the launcher and Metal probe only.
- `native` builds the host tools and ARM64 support libraries. `test` includes `native`, then checks gamepad positions, graphics policy, synchronization, calling conventions, Metal and other paths. You may skip this section when making a personal build because `build` compiles the dependencies.
- `Pinned source workspace ready` means the source tree has been prepared.

## 4. Check your files and compile

Point `GAME` to the folder containing the following files. Keep paths quoted. Remove unrelated archives, saves, documents and links from the working copy. These tools do not process encrypted images or provide instructions for obtaining or decrypting games.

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

`check` reads the folder, sizes, version and structure. `build` additionally runs upstream validation, computes per-file digests, statically recompiles the local module and verifies the target platform. The generator expects a specific program layout. A different executable with the same version can still fail. Do not bypass these checks. The first build compiles 358 units. Some large units take time. Matching inputs, compiler and flags let the next run reuse completed objects.

Look for `Local unsigned build ready` and the path to your private app. This unsigned bundle contains code generated from your game and cannot be installed directly. Keep it private. Retain the original input directory for signing and transfer.

## 5. Sign locally and install for the first time

1. Sign in locally in Xcode → Settings → Accounts and choose your development team. Connect the iPad by cable, trust the Mac and pair it in Devices and Simulators. If prompted, follow [Apple's Developer Mode guide](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device) on the device.
2. Replace the placeholders below. Set your own Team ID and run `sign`. Automatic signing allows Xcode to request or update development provisioning with Apple. This creates `BB iPad` with the identifier `local.bbipad.source.YourTeamID`. If that identifier already exists, read the last section first.
3. Find the exact iPad identifier locally. Do not paste the command output into a chat, issue or remote log.

```sh
export BB_TEAM="YOUR_TEAM_ID"
python3 bb.py sign --game "$GAME" -j 3
xcrun devicectl list devices
DEVICE="YOUR_IPAD_IDENTIFIER"
```

Stop here if you only need the signed app. For a first install, confirm the target, power and free space. The next step installs an app and copies about 31 GB. `install` includes the build and signing steps, so the separate `sign` is optional.

```sh
python3 bb.py install --game "$GAME" --device "$DEVICE" --confirm -j 3
```

- Keep the iPad connected and unlocked. The installer checks the device type and app identifier before copying files to `Documents/game` in batches. Avoid opening the game during transfer. The launcher opens automatically after transfer. Keep it in front while it checks the files and Metal.
- The installer prints `Installed` only after receiving the expected verification receipt for this invocation. Installing the app, verifying the launcher and testing gameplay are separate milestones. The script does not start gameplay.
- See [Apple's guide to running an app](https://developer.apple.com/documentation/xcode/running-your-app-in-simulator-or-on-a-device) for pairing, signing and provisioning issues.

## 6. Interruptions, updates and saves

| Situation | What to do |
| --- | --- |
| Free developer app limit | The iPad can refuse a new app even after a successful build and signing with sufficient storage. Keep existing apps and saves. When a slot is available, retry the first install in section 5. Omit `--resume` if the transfer never started |
| Interrupted first transfer | Keep the same workspace, device, team and inputs. With gameplay closed, retry the command below. Only missing files can be added |
| Unexpected files, partial files or failed verification | Stop and inspect the local source. Preserve the app and its data. Do not force an overwrite |
| Existing app, re-signing or upgrade | Only first installs and matching interrupted transfers are supported. The installer refuses to replace the app. Save in-game, return to the title screen, back up the app's `user` folder via Finder → Files, then verify `user/savedata` and file sizes. Keep the original app and backup until you have a verified upgrade procedure |
| Signing, capability or SDK failures | Check the team, pairing, components and provisioning in Xcode. Keep signing and system security enabled |
| Memory pressure or compiler exit | Close other large builds and retry with `-j 1`. After toolchain changes, try a fresh `BB_WORK` if caches conflict |
| Stutter or ghosting | See [settings and controls](PLAY.md). Select the mode before starting gameplay |

```sh
python3 bb.py install --game "$GAME" --device "$DEVICE" --confirm --resume -j 3
```

Keep all input data, generated code, app bundles, signing information, saves, device identifiers and raw logs with absolute paths private. See [safe reporting](../SECURITY.md).
