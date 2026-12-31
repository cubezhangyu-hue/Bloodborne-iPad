<p align="center"><img src="mini/Moon.png" alt="Original moon and spires icon" width="84" height="84"></p>

# Bloodborne-iPad

[简体中文](README.md) · **[Download source ZIP on your computer](https://github.com/cubezhangyu-hue/Bloodborne-iPad/archive/refs/heads/main.zip)** · [Mac build and install](docs/BUILD.en.md) · [Windows](docs/WINDOWS.md) · [Settings and measurements](docs/PLAY.md) · [Credits and licenses](NOTICE.md)

An unofficial, experimental iPadOS compatibility project for Bloodborne. **Source and tools only. No game, keys, official artwork, saves or installable IPA are included.**

**[Open the 0.11 source preview release](https://github.com/cubezhangyu-hue/Bloodborne-iPad/releases/tag/v0.11.0-preview.1)** · The Mac build, signing and simulator launch passed. Installation on a physical iPad remains unverified because the test device reached its free developer app limit.

## Install on iPad with a coding agent on your computer

Open a coding agent with local terminal access on your **Mac or Windows PC** and paste this one-line request. The agent downloads the source for you.

```text
Get https://github.com/cubezhangyu-hue/Bloodborne-iPad on this computer and follow AGENTS.md to install it on my iPad, check prerequisites, build from my own CUSA03023 1.09 folder, use only my designated Mac if starting from Windows, ask me to confirm the team and iPad before signing and installation, never replace an app or upload my game, saves or credentials.
```

1. **Prepare the computer.** Building and signing require an Apple silicon Mac with full Xcode. Windows can run preparation checks and use your designated Mac over an existing SSH connection.
2. **Supply your own game folder.** Give the agent the local path to a lawfully obtained, readable PS4 **CUSA03023** folder with update **1.09** already merged. Only this edition is supported. Sign in to your Apple account locally in Xcode.
3. **Connect your iPad.** Attach the unlocked iPad to the Mac by USB and confirm the signing team and target device. You need iPadOS 26 or later. Allow 40 GB of free space and have a controller ready. Wait for BB iPad to finish its checks before starting the game.

For computer setup alone, tell the agent to stop after the environment checks and project setup, before signing or accessing the iPad. [Read the agent procedure](AGENTS.md)

### Manual download

On the repository page select the green **Code → Download ZIP**, extract it and follow the [Mac guide](docs/BUILD.en.md) in the folder containing `bb.py`. You can also use the Git commands below. [Remote builds from Windows](docs/WINDOWS.md) require Git clones on both computers.

## Choose a route

| Available hardware | What you can do | Guide |
| --- | --- | --- |
| Apple silicon Mac | Prepare dependencies, build the simulator launcher and ARM64 app, sign and install | [Build guide](docs/BUILD.en.md) |
| Windows | Check out the source, check your input offline, download and verify dependencies for a Mac | [PowerShell steps](docs/WINDOWS.md) |
| Windows and a trusted Mac | Start builds on the Mac over an existing SSH connection, with the iPad connected to the Mac | [Remote builds](docs/WINDOWS.md) |
| iPad alone | Run your personal app after building, signing and installing from a Mac | [Requirements](docs/BUILD.en.md) |

This build uses [Xcode and the iOS SDK](https://developer.apple.com/support/xcode/). The Windows entry point cannot build or sign an iPad app locally. This project has no desktop gameplay mode for Windows or macOS.

## Try the launcher first

On an Apple silicon Mac with full Xcode, Python 3.11+, CMake 3.25+, Ninja and pkg-config, these commands check the source and build the simulator launcher without game files or development signing.

```sh
git clone https://github.com/cubezhangyu-hue/Bloodborne-iPad.git
cd Bloodborne-iPad
python3 bb.py doctor
python3 bb.py selftest
python3 bb.py setup
python3 bb.py simulator
```

The first `setup` verifies [23 pinned downloads](sources.lock.json) in a sibling directory called `BB-iPad.local`. Keep this private directory out of version control and cloud sync. `simulator` prints the app path. See the [build guide](docs/BUILD.en.md) for launch instructions.

## First run

- The main tuning target is a 2316 × 1512 iPad mini. Try **双级插帧 → 增强 504p** (two-stage interpolation, enhanced 504p). Temporal reconstruction takes the scene from 772 × 504 to 1544 × 1008. Interpolation runs at that size, followed by spatial scaling to 2316 × 1512. It retains the original model detail and 4× texture filtering.
- For lower input latency choose **真实帧** (real frames). A displayed 60 FPS may include generated frames. Camera motion, combat, heat, memory pressure and first-use shader compilation affect frame times. Other screens or MetalFX capabilities may trigger a fallback.
- Press **L3 + R3** for runtime settings. To exit safely, select Quit Game inside the game, return to the title screen and wait for the save to complete before closing the app. See the [settings guide](docs/PLAY.md).

## Project and license

On an Apple silicon Mac, the tools statically recompile a program you supply into an ARM64 module. The app renders locally on iPad with Metal. It includes a Chinese launcher, controller position correction, MetalFX upscaling and optional frame interpolation. Built on [bloodborne-ios](https://github.com/bloodborne-native/bloodborne-ios) and [bloodborne-runtime](https://github.com/bloodborne-native/bloodborne-runtime).

[Agent rules](AGENTS.md) · [中文教程](docs/BUILD.zh-CN.md) · [Contribute](CONTRIBUTING.md) · [Privacy](SECURITY.md) · [GPL-3.0-or-later](LICENSE)

Code changes are available under GPL-3.0-or-later. Fonts, upstream components and trademarks retain their own terms. This independent project has no affiliation with or endorsement from Sony Interactive Entertainment, FromSoftware or the upstream maintainers. Keep game data and personal build products out of issues, pull requests and release attachments.
