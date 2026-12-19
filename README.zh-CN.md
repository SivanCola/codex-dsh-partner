# Codex DSH Partner

![version](https://img.shields.io/badge/version-v0.3.0-blue)

[English](README.md)

安装后，直接在 Codex 里让 DeepSeek Harness 写代码、跑测试，由 Codex 规划和验收，无需额外设置插件。

## 安装

需要 macOS/Linux、Git、Python 3.9+、支持插件的 Codex CLI，以及本机已配置可用、PATH 中可找到 `dsh` 的 [DeepSeek Harness（DSH）](https://github.com/deepseek-ai/deepseek-harness)。

复制执行以下两行，从 GitHub 安装。

```sh
codex plugin marketplace add SivanCola/codex-dsh-partner --ref main
codex plugin add codex-dsh-partner@codex-dsh-partner
```

如需固定 v0.3.0，将第一行的 `--ref main` 换为 `--ref v0.3.0`。main 与固定版本二选一。

在项目里开启**新的 Codex 会话**，直接用自然语言点名插件并描述需求。

```text
请用 Codex DSH Partner 修复 src/parse.py 收到 None 时的异常，并补充回归测试。
```

插件已包含 Skill，并沿用 DSH 本身的认证。无需复制 Skill、修改 AGENTS.md、单独配置插件 API Key 或运行脚本。

## 使用时会发生什么

Codex 规划任务，DSH 写代码、跑测试，再由 Codex 独立审查改动并验证结果。检查失败时，Codex 会把修复要求发回原 DSH 会话继续返工。

任务文本、源码及 DSH 可读取的其他文件，可能交给其配置的模型提供方处理。只提供任务所需上下文，不发送密钥、完整会话或无关私有数据。

可选用 `codex plugin list` 查看版本和启用状态。固定版本安装应显示 0.3.0。

不保证每次都会自动选中 Skill。未选中时，可以显式调用。

```text
$codex-dsh-partner:codex-dsh-partner 修复 src/parse.py 收到 None 时的异常，并补充回归测试。
```

## 可选 ZIP 安装

下载 [codex-dsh-partner-0.3.0.zip](https://github.com/SivanCola/codex-dsh-partner/releases/download/v0.3.0/codex-dsh-partner-0.3.0.zip)，解压到稳定位置。在解压后含 `.agents/plugins/marketplace.json` 的根目录，执行以下两行。

```sh
codex plugin marketplace add "$PWD"
codex plugin add codex-dsh-partner@codex-dsh-partner
```

保留该目录，之后开启新的 Codex 会话。

如果用过 deepseek-forge，安装本插件后，将已有规则中的调用更新为 `$codex-dsh-partner:codex-dsh-partner`，并只保留一套默认调度规则。旧插件不会自动移除。

[高级指南](docs/advanced.zh-CN.md)
