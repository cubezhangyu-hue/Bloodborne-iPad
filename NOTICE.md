# Sources, changes and rights / 来源、修改与权利

This independent source project is for local interoperability with an owner-supplied game. It is unaffiliated with Sony Interactive Entertainment, FromSoftware, the upstream maintainers, Apple or Microsoft. Bloodborne and other names identify the software or hardware involved. All trademarks remain with their holders. No endorsement is implied.

本项目独立维护，仅提供适配源码及有许可的界面资源。相关名称用于标明兼容目标，商标及游戏权利归各自权利人。源码许可不涵盖游戏。请仅在拥有相应权利、符合所在地法律及适用许可的前提下使用本人提供的文件。

## Distribution / 发布范围

- The project changes are offered under **[GPL-3.0-or-later](LICENSE)**, without warranty. Keep existing notices, mark further changes and dates, and comply with the terms of each component. The earlier [GPL v2 text](licenses/GPL-2.0.txt) accompanies materials whose original grant permits later GPL versions.
- The license applies to project code and original project artwork. The font has its own terms below. Dependency archives remain under their respective terms. Their exact versions and SHA-256 hashes are recorded in [sources.lock.json](sources.lock.json).
- No game executable, original assets, game music, official artwork, keys, firmware, personal save, device identifier, signing profile, precompiled module or app package is distributed. The build generates local content from files you supply. Treat the entire build tree and output as private. Do not redistribute them through this project.
- 代码修改和原创图标采用 GPL-3.0-or-later，字体另按 OFL 授权。请保留上游声明及修改日期。构建期间会在本机生成与本人游戏相关的文件。不要把它们上传到仓库、Issue 或发布附件。

## Change notice · 2026-12-31 / 修改声明

The Bloodborne-iPad contributors adapted the following components for iPadOS. Upstream authors retain their original copyrights. The links identify the exact source revisions used by the builder.

| Component | Original source and notice | Changes or use |
| --- | --- | --- |
| iOS host | [bloodborne-ios at 2491c43](https://github.com/bloodborne-native/bloodborne-ios/tree/2491c432c9e3ce546b37b054e18af3a15403dcff) · GPL-3.0-or-later | Adapted startup, orientation and Xcode integration in `mini/RuntimeEntry.c`, `mini/Landscape.m` and `mini/CMakeLists.txt`. Added a UIKit launcher, private build checks, controller handling and graphics policy |
| Runtime base | [bloodborne-runtime at 54f37fb](https://github.com/bloodborne-native/bloodborne-runtime/blob/54f37fb4312fc1785a6388cde3b3c61546d4e2b9/docs/CREDITS.md) · GPL-2.0-or-later | Base for the iOS build scripts adapted in `overlay/`, host utilities, patch metadata and local preparation |
| Renderer and runtime | [bloodborne-runtime at d2839a2](https://github.com/bloodborne-native/bloodborne-runtime/tree/d2839a27c27c731d9a0ff2f9284eb348cc3c72b1) · GPL-3.0-or-later | [Unified diff](patches/runtime-next.patch) across 36 source files including Metal presentation, shader handling, frame timing, CPU synchronization, menu text and input. File headers identify changed paths. Upstream notices remain in the staged tree |
| CPU and recompiler | [bbcpu at 3f9b6c1](https://github.com/bloodborne-native/bbcpu/tree/3f9b6c1a11d5a443ee2e556a0d1f3aec4a73f0ca) and [bloodborne-recomp at bc2b172](https://github.com/bloodborne-native/bloodborne-recomp/blob/bc2b17231420353f8727bf94353ec3b0e62dd5cf/docs/CREDITS.md) · GPL-2.0-or-later | Pinned tools and local adapters. Generated code and personal profile data stay outside Git |

The renderer lineage includes [shadPS4](https://github.com/shadps4-emu/shadPS4), [bbport](https://github.com/deadinside28/bloodborne_pc) and other contributors. See the preserved [runtime credits](licenses/RUNTIME-CREDITS.md) and [upstream history](licenses/RUNTIME-UPSTREAM.md) for individual credits, community patch authors and license details. These two files describe the wider upstream project. Their local links were adjusted for this export on 2026-12-31.

本次修改包括 iPad 启动页和横屏适配、Metal 显示与同步、画质和帧率选项、手柄位置校正、本机构建和完整性检查。表中列出上游版本。运行库的来源记录和个人贡献者署名保留在上述两个文件中。

## Interface assets / 界面资源

- The original moon and spires illustration is drawn by [Moon.swift](mini/Moon.swift). Running `xcrun swift Moon.swift` inside a working copy of `mini` writes the AppIcon PNG. The same file is used for `Moon.png`. No official art is embedded. Where available, the launcher can display the owner's own local cover at runtime.
- **Mini Menu Han** is a renamed weight-450 subset of Noto Sans SC. Copyright 2014–2021 Adobe, reserved font name “Source”. Distributed under [SIL Open Font License 1.1](mini/Typography/OFL.txt). See [origin and input hash](mini/Typography/FontOrigin.txt) and [subset recipe](mini/menu-font.py). The recipe is optional. After a native build, use fontTools 4.69.1 with the verified `noto.ttf` and `OFL.txt` inputs in one folder. Run the staged `mini/menu-font.py` with that directory as its argument. It writes the result under `private/font-rebuild`.
- 原创月夜图标可以从绘图源码重建。中文字库为已改名的 Noto Sans SC 子集，仓库和 App 内均附 OFL 声明。启动时可读取用户本机游戏目录的封面，公开仓库中没有这张图片。

## Additional upstream downloads / 其他源码依赖

Each entry below links to an upstream license or notice at the revision in the lock file. Check the accompanying files in the extracted archives, particularly for components with multiple licenses. System SDKs and Apple signing services are supplied separately.

| Source | Upstream notice |
| --- | --- |
| ocornut/imgui | [LICENSE.txt](https://github.com/ocornut/imgui/blob/f1cc2ae15e53a861a874c3034aae6798fde194ab/LICENSE.txt) |
| FireBurn/FSR-Vulkan | [LICENSE.txt](https://github.com/FireBurn/FSR-Vulkan/blob/c64f093404125e960813f95f1996c14780f0dd69/LICENSE.txt) |
| Thealexbarney/LibAtrac9 | [LICENSE](https://github.com/Thealexbarney/LibAtrac9/blob/efca2e3af35562a09a9bb6deed90e45b4b824dc4/LICENSE) |
| zyantific/zydis | [LICENSE](https://github.com/zyantific/zydis/blob/v4.1.1/LICENSE) |
| zyantific/zycore-c | [LICENSE](https://github.com/zyantific/zycore-c/blob/0b2432ced0884fd152b471d97ecf0258ff4d859f/LICENSE) |
| KhronosGroup/glslang | [LICENSE.txt](https://github.com/KhronosGroup/glslang/blob/16.1.0/LICENSE.txt) |
| libsdl-org/SDL | [LICENSE.txt](https://github.com/libsdl-org/SDL/blob/release-3.4.18/LICENSE.txt) |
| KhronosGroup/Vulkan-Headers | [LICENSE.md](https://github.com/KhronosGroup/Vulkan-Headers/blob/v1.4.365/LICENSE.md) |
| KhronosGroup/SPIRV-Cross | [LICENSE](https://github.com/KhronosGroup/SPIRV-Cross/blob/vulkan-sdk-1.4.363.0/LICENSE) |
| fmtlib/fmt | [LICENSE](https://github.com/fmtlib/fmt/blob/12.0.0/LICENSE) |
| Neargye/magic_enum | [LICENSE](https://github.com/Neargye/magic_enum/blob/v0.9.7/LICENSE) |
| Tessil/robin-map | [LICENSE](https://github.com/Tessil/robin-map/blob/v1.4.0/LICENSE) |
| herumi/xbyak | [COPYRIGHT](https://github.com/herumi/xbyak/blob/v7.43/COPYRIGHT) |
| GPUOpen-LibrariesAndSDKs/VulkanMemoryAllocator | [LICENSE.txt](https://github.com/GPUOpen-LibrariesAndSDKs/VulkanMemoryAllocator/blob/v3.3.0/LICENSE.txt) |
| richgel999/miniz | [LICENSE](https://github.com/richgel999/miniz/blob/3.1.2/LICENSE) |
| Cyan4973/xxHash | [LICENSE](https://github.com/Cyan4973/xxHash/blob/v0.8.3/LICENSE) |
| FFmpeg/FFmpeg | [LICENSE.md](https://github.com/FFmpeg/FFmpeg/blob/n7.1.2/LICENSE.md) |
| boostorg/boost | [LICENSE_1_0.txt](https://github.com/boostorg/boost/blob/boost-1.89.0/LICENSE_1_0.txt) |
