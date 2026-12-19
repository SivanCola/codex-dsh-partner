# DSH Partner

<img src="plugins/codex-dsh-partner/assets/logo.png" width="72" alt="DSH Partner">

![version](https://img.shields.io/badge/version-v0.3.1-blue)

[English](README.md)

让本机 DeepSeek Harness（DSH）在可写项目中修改文件，执行限定范围的编程任务并跑测试，由 Codex 规划、独立审查验收，发现问题时在原 DSH 会话返工。**SivanCola 独立开发，非官方，未经 OpenAI 或 DeepSeek 背书。**

## 从 GitHub 安装

需要 macOS/Linux、Git、Python 3.9+、支持插件的 Codex CLI、可写目标项目，以及本机已安装配置好、PATH 中可找到 `dsh` 的 [DSH](https://github.com/deepseek-ai/deepseek-harness)。

```sh
codex plugin marketplace add SivanCola/codex-dsh-partner --ref main
codex plugin add codex-dsh-partner@codex-dsh-partner
```

GitHub marketplace、安装 ID、技能名和目录保留 `codex-dsh-partner` 以兼容已有安装。如需固定 v0.3.1，将 `--ref main` 换为 `--ref v0.3.1`。在项目里开启**新的 Codex 会话**：

```text
请用 DSH Partner 修复 src/parse.py 收到 None 时的异常，并补充回归测试。
```

需要时可显式选择技能：

```text
$codex-dsh-partner:codex-dsh-partner 修复 src/parse.py 的 None 异常并验证结果。
```

普通用户无需修改规则、全局配置、单独设置插件 API Key 或手动运行脚本；沿用 DSH 已有提供方配置。派发前，Codex 会说明准备写入的项目范围，并告知任务、代码和可访问文件可能由该提供方处理。用户禁止写入、派发或外发时优先遵守。技能不会默认接管全部开发请求。

## 下载与本地安装

下载 [codex-dsh-partner-0.3.1.zip](https://github.com/SivanCola/codex-dsh-partner/releases/download/v0.3.1/codex-dsh-partner-0.3.1.zip)，解压到稳定位置，在含 `.agents/plugins/marketplace.json` 的解压根目录执行：

```sh
codex plugin marketplace add "$PWD"
codex plugin add codex-dsh-partner@codex-dsh-partner
```

保留该目录，用 `codex plugin list` 确认启用状态和版本（本版为 0.3.1），再开启新会话。

单独的 `dsh-partner-0.3.1-submission.zip` 仅供目录审核，见[提交说明](docs/submission.md)。

[隐私](docs/privacy.md) · [支持](docs/support.md) · [条款](docs/terms.md) · [MIT 许可](LICENSE) · [高级指南](docs/advanced.zh-CN.md)

支持入口：[GitHub Issues](https://github.com/SivanCola/codex-dsh-partner/issues/new)。只提交脱敏示例，敏感信息和私有代码不要贴在公开工单。Codex、DSH 和上游提供方分别适用各自政策；本地文件、会话与删除控制见隐私说明。
