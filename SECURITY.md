# 安全、隐私和问题反馈 / Security and privacy

## 只分享最少的信息

反馈构建错误时，通常只需要仓库短版本号、系统与工具版本、阶段名和经过脱敏的一两行错误。反馈画质问题时，可以写设备型号、画质模式、操作场景和真实帧区间。避免给出可追踪到个人的细节。

- 请勿上传游戏目录、模块、游戏补丁包、密钥、存档、截图、录屏、崩溃转储、完整日志、签名资料、序列号、设备 ID、团队 ID、账号邮箱、绝对路径、网络地址或授权码。
- 保留 `BB-iPad.local` 为本机私有目录。App 的「文件」共享目录可能含有游戏、日志、进度和设置。不要将它整个拖入聊天或工单。安装器只会在明确选择的 iPad 上进行本地传输。
- `setup` 和 `prefetch` 会向依赖服务器下载源码。`sign`、`install` 可能联系 Apple 开发服务。`remote` 将命令和路径传给你指定的 Mac。请在信任的环境中操作。无需向维护者或 Agent 提供账号密码和私钥。
- 如果不慎发布了有效凭据，请先在发行方撤销或轮换。删除帖子并不能使已泄露的凭据失效。若发现安全隐患，优先使用仓库的私密漏洞报告功能（如已启用）。如果不可用，只公开询问如何私下联系，避免贴出漏洞细节或个人文件。

## Minimal reports

A build report usually needs a short commit ID, OS and tool versions, a stage name and one or two redacted error lines. For graphics issues, include the device model, selected mode, a description of the scene and the real-frame range.

- Never attach game data, modules, patch packs, keys, saves, screenshots, recordings, crash dumps, full logs, signing material, serial numbers, device or team identifiers, account email addresses, absolute paths, network details or authorization codes.
- Keep `BB-iPad.local` private. The app's file-sharing area may contain the game, logs, progress and settings. Never upload the entire container. Installation transfers local data to the iPad you explicitly choose.
- `setup` and `prefetch` contact upstream download hosts. `sign` and `install` may contact Apple developer services. `remote` sends commands and paths to the chosen Mac. Use a trusted environment. Maintainers and coding agents do not need passwords or private keys.
- If a credential is exposed, revoke or rotate it at the issuer. Removing the post alone cannot invalidate it. For security issues use private vulnerability reporting if available. Otherwise request a private contact channel without revealing sensitive details.

[中文首页](README.md) · [English](README.en.md) · [Contributing](CONTRIBUTING.md)
