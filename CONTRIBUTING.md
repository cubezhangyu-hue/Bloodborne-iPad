# 贡献指南 / Contributing

## 参与改进

欢迎提交能独立审阅的源码、测试和文档变更。请先阅读[来源与许可](NOTICE.md)和[隐私说明](SECURITY.md)。请确认自己有权提交修改，并保留原作者和许可证声明。提到第三方实现时附上项目链接和准确的提交版本。

1. 使用干净的克隆目录。把游戏、签名、生成物和实验日志保存在仓库外。
2. 为行为变更补充合成数据测试。一般改动运行 `python3 bb.py selftest`。涉及显示、手柄或同步时，在 Apple 芯片 Mac 上运行 `python3 bb.py simulator` 和 `python3 bb.py test`。
3. 修改上游补丁时，保留准确的来源和修改日期。验证全新工作目录能从锁定版本无模糊匹配地应用补丁。未经审查不要更改依赖摘要。
4. 仅暂存指定的源码和文档。阅读完整差异并检查作者邮箱。运行下列命令。审查脚本只是辅助，不能替代人工审阅。
5. PR 请区分主机测试、模拟器检查、真机安装、实际游玩，并把真实帧和插帧后的显示帧分开。不要附带游戏资源或原始日志。

```sh
git diff --cached --stat
git diff --cached --check
git diff --cached
python3 tools/audit.py
```

## Make a reviewable change

Read [credits and licensing](NOTICE.md) and [privacy](SECURITY.md). Submit only changes you have the right to share. Retain original notices. Cite third-party work by source URL and revision.

1. Use a clean checkout. Keep input, signing files, generated material and experiment logs outside Git.
2. Add synthetic-data tests for behavior changes. Run `python3 bb.py selftest`. For display, controller or synchronization changes also run `python3 bb.py simulator` and `python3 bb.py test` on an Apple silicon Mac.
3. Record upstream patch sources and change dates. Test a new workspace with zero patch fuzz. Review the actual release and license before changing a pinned digest.
4. Stage specific files only. Review the full diff and author email. Run the commands above. The audit checks the Git index against a restricted set of file types, known artwork and font digests, and common privacy patterns. It cannot establish ownership or detect every secret.
5. In a PR, distinguish host tests, simulator, device installation and play. Separate real and interpolated frame counts. Keep game resources and unredacted logs private.

[中文首页](README.md) · [English](README.en.md)
