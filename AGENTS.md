# Install and maintain Bloodborne-iPad

[中文](README.md) · [English](README.en.md) · [Mac 中文](docs/BUILD.zh-CN.md) · [Mac English](docs/BUILD.en.md) · [Windows](docs/WINDOWS.md)

## 由电脑上的 Agent 安装到 iPad

> 请在这台电脑上获取 https://github.com/cubezhangyu-hue/Bloodborne-iPad 并按 AGENTS.md 帮我安装到 iPad，先检查环境，再用我自备的 CUSA03023 1.09 目录编译，Windows 端只连接我指定的 Mac，签名和安装前请我确认团队和设备，禁止覆盖已有 App 或上传游戏、存档和凭据。

## Install on iPad from a computer

> Get https://github.com/cubezhangyu-hue/Bloodborne-iPad on this computer and follow AGENTS.md to install it on my iPad, check prerequisites, build from my own CUSA03023 1.09 folder, use only my designated Mac if starting from Windows, ask me to confirm the team and iPad before signing and installation, never replace an app or upload my game, saves or credentials.

## Local agent procedure

1. Use a trusted local terminal. Read the relevant build guide first. Inspect existing checkouts with `git status --short` and `git remote get-url origin`. Preserve local edits. In a new directory clone `https://github.com/cubezhangyu-hue/Bloodborne-iPad.git`. Report the revision from `git rev-parse --short HEAD`. Do not use a global install or pipe downloaded scripts into a shell.
2. Determine the OS, CPU architecture, tools and free space. Use Python 3.11 or later. On Apple silicon macOS run `python3 bb.py doctor`, `python3 bb.py selftest` and `python3 bb.py setup`. Keep the build directory private and outside any Git tree. On Windows use `py -3 bb.py doctor` and `py -3 bb.py setup`. Windows setup runs the offline tests. Optional `prefetch` downloads only pinned source archives. Explain missing prerequisites. Use trusted installers with permission. Never change security settings, enable services or enter credentials for the user.
3. For the iPad installation request above, continue through steps 4–8 after setup. If the request is only for a computer setup, report the completed steps and stop before signing and device access. If requested, build the launcher with `python3 bb.py simulator` or the Mac test suite with `python3 bb.py test`. A simulator cannot run the game.
4. For a personal build, use only a specific folder the owner has supplied. Ask for the missing path once if needed. Never search their drives, download game materials, process encrypted packages or request keys. Run `check --game` first. The supported input is a readable, merged CUSA03023 1.09 tree outside the checkout and build folder. On a Mac run `python3 bb.py build --game "$GAME"`. This generates a private, unsigned app. Do not place it under Git, attach it to issues, or share it.
5. Windows can control a separate approved Apple silicon Mac. Use only an existing, trusted SSH alias with verified host keys and matching clean checkouts. The Mac must already have access to its own permitted game directory. Never transmit the Windows game directory, agent credentials or personal files. If no Mac is available, provide the handoff steps in [WINDOWS.md](docs/WINDOWS.md). State exactly which stages remain.
6. **Signing and installation need owner confirmation.** State which team and iPad the next step would affect. Let the owner sign in to Xcode and complete pairing or Developer Mode on the device. Use local `BB_TEAM` and the exact device ID. Never ask for a password, Apple account token, signing key, certificate or provisioning profile in chat. Do not echo full identifiers in reports. A trusted local human can run the final command from the guide.
7. For an explicitly authorized first install use `install --game "$GAME" --device "$DEVICE" --confirm` on the Mac. Never uninstall, replace or force-quit an existing app. When a previous copy was interrupted, use `--resume` only for the same team, device, workspace and input after confirmation. Never modify saves. If the device reports unexpected content, stop without changing it.
8. Distinguish setup, source verification, compilation, signing, device transfer, launcher verification and gameplay. Report what passed, what failed and the next local step. A receipt does not prove gameplay. Keep paths, hardware IDs, full logs, backups, profiles, screenshots, game content and generated code private.

## Contributor boundaries

The public project consists only of this launcher, source adapters, audited upstream patches, tests, guides and licensed interface resources. Keep modifications narrow. Preserve all notices, pin and verify new dependencies and run `python3 bb.py selftest`. For changes to the runtime, test on macOS. Review `git diff --cached` and run `python3 tools/audit.py`. Never publish or push changes solely because an installation was requested.
