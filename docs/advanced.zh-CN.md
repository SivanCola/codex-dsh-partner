# Codex DSH Partner 高级指南

![version](https://img.shields.io/badge/version-v0.3.0-blue)

[普通用户指南](../README.zh-CN.md) · [English](advanced.md) · Python 3.9+ 标准库 · macOS/Linux

本页为可选说明，日常使用只需阅读普通用户指南。仓库辅助脚本和测试命令应在仓库根目录运行，而非 docs 目录。

让 Codex 负责规划和验证，本机 DeepSeek Harness（DSH）负责写代码、跑测试。检查失败时，Codex 会把修复要求发回原 DSH 会话继续返工。安装插件即可使用随附的 Skill，无需独立拷贝，也无需配置插件 API Key。marketplace、插件和 Skill 均使用 `codex-dsh-partner` 这个名称。

## 环境检查与详细用法

1. 准备 **macOS/Linux、Python 3.9+、Git、支持 `plugin` 的 Codex CLI**，以及 [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)。先独立安装 DSH，通过其支持的流程在本机配置模型、提供方和认证，并确保 `dsh` 在 PATH 中。插件使用 DSH 本身的认证，无需重复配置。运行以下命令完成基础检查。

   ```sh
   python3 --version
   git --version
   codex --version
   codex plugin --help
   command -v dsh
   ```

2. 首选从 GitHub 安装，复制执行以下两行：

   ```sh
   codex plugin marketplace add SivanCola/codex-dsh-partner --ref main
   codex plugin add codex-dsh-partner@codex-dsh-partner
   ```

   `main` 与固定版本**二选一**：如需固定 v0.3.0，将第一行的 `--ref main` 换为 `--ref v0.3.0`，只执行所选方案。

3. 运行 `codex plugin list`，确认 `codex-dsh-partner` 已启用且版本符合预期（固定版本应为 0.3.0）。在目标项目中开启**新的 Codex 会话**，然后直接提需求：

   ```text
   修复 src/parse.py 收到 None 时的异常，并补充回归测试。
   ```

   也可显式选择内置 Skill：

   ```text
   $codex-dsh-partner:codex-dsh-partner 修复 src/parse.py 收到 None 时的异常。None 应返回 []，其他行为不变。只改 src/parse.py 和对应测试，保留已有改动，运行 python3 -m unittest tests.test_parse。报告实际改动、检查结果和未验证项。
   ```

已允许隐式选择技能，但默认调度**不是强制机制**，不保证每次请求都会触发。需要时使用上述完整插件限定名称（Codex 0.179.0 加载的名称）。也可复制下文 AGENTS.md 规则设置项目默认行为。

任务文本、源码及 DSH 可读取的其他文件，可能交给其配置的模型提供方处理。只提供任务所需上下文，不发送密钥、完整会话或无关私有数据。权限及恢复边界见下文。

## 可选 AGENTS.md 默认规则

可按需将下文复制到 AGENTS.md。插件不会写入项目或用户规则。codex-dsh-partner 与全局 dsh-dispatch 的默认调度规则**只选其一**，避免重复派发。

```markdown
需要实际修改项目的开发任务默认使用 $codex-dsh-partner:codex-dsh-partner。Codex 负责规划、独立审查和测试验证，本机 DSH 实现改动并在原会话中返工。先检查基线与已有改动，明确允许路径和验收条件。纯问答、仅规划/审查/Git 交付、要求亲自实现或禁止外发时不自动派发。若 CODEX_DSH_WORKER 已设，不得再派发。执行器不得操作 Git 交付。失败先检查部分改动，不盲目重试或自动回滚。
```

## 可选本地安装与升级

如需 ZIP 安装，下载 [codex-dsh-partner-0.3.0.zip](https://github.com/SivanCola/codex-dsh-partner/releases/download/v0.3.0/codex-dsh-partner-0.3.0.zip)，解压到稳定位置，在解压后**含 `.agents/plugins/marketplace.json` 的根目录**打开终端并运行：

```sh
codex plugin marketplace add "$PWD"
codex plugin add codex-dsh-partner@codex-dsh-partner
```

保留该目录作为本地 marketplace 来源。用 `codex plugin list` 确认版本和启用状态，之后开启新会话。

<details>
<summary>插件开发者可展开查看本地源码重装方法</summary>

ZIP 用户使用上方安装命令即可。开发插件时，在本地源码仓库修改后，可使用辅助脚本刷新注册和缓存。

```sh
scripts/reinstall-local-plugin.sh --dry-run
# 可选：使用独立 Codex home
mkdir -p /absolute/path/to/codex-home
CODEX_HOME=/absolute/path/to/codex-home scripts/reinstall-local-plugin.sh
```

安装脚本保持可执行，支持 CODEX_HOME，实际安装时会先创建缺失的目录。脚本检查包结构、刷新本地 marketplace、重装并核对缓存内容。`--dry-run` 不创建目录、不改文件、不调用 Codex。`--no-clean` 跳过字节码清理。清理会拒绝符号链接根目录、内部链接及意外内容，仅删除普通 .pyc 文件和空 __pycache__ 目录。实际安装会修改指定 Codex home 内的插件注册与缓存。脚本仅忽略首装时精确匹配的 marketplace 未配置错误，遇到其他 CLI 错误会停止。之后开启新 Codex 会话。

</details>

**从 deepseek-forge 迁移：**按上文安装新身份，并把项目规则更新为 `$codex-dsh-partner:codex-dsh-partner`。旧插件、新插件和全局 dsh-dispatch 只保留一套默认调度规则，避免重复派发。切换后可自行移除旧插件及旧 marketplace；安装器不会替你移除：

```sh
# 迁移完成后可选的手动清理
codex plugin remove deepseek-forge@deepseek-forge
codex plugin marketplace remove deepseek-forge
```

**从 0.2 升级。**旧 API patch 生成、patch 应用循环、MCP 工具及配置均已移除。旧工具名和 API/loop 环境配置不再有效。任务改用新技能，不提供 Claude 集成。独立分支规划器仍保留。如果曾自行添加旧版外部 API/MCP 配置，请手动移除。无需为本插件单独配置凭据。

## 默认范围与职责

选中本技能后，默认处理需要实际修改项目的功能实现、修复、重构、补充有效测试和项目文档修改。纯问答、只规划/审查、只做 Git 交付、要求 Codex 亲自实现或禁止模型外发时不自动派发。

1. Codex 确认项目规则、数据限制、允许路径和验收条件。派发前记录 HEAD、暂存、未暂存、未跟踪文件的原始基线。保留已有改动，尤其同文件差异；必要时隔离工作，避免并发写。
2. 给 DSH 最小充分任务。DSH 实现并运行指定检查，权限或范围不足时停止。不得再调度代理、暂存、提交、切分支、推送、发布、发消息、读密钥、改权限或全局配置。
3. Codex 将实际 diff、暂存区和未跟踪文件与原始基线比对，审查代码后独立执行验收。模型报告需要核实，不能当作通过证据。
4. 发现缺陷后，在**原 cwd** 用 `--resume session-…` 发送复现输入、实际和期望行为、修复范围。每轮重新独立验收。只有 Codex 负责用户授权的 Git 交付及对外沟通。

## 高级用法：直接调用调度脚本

日常使用只需按[普通用户指南](../README.zh-CN.md)向 Codex 提需求，无需手动运行脚本。如需直接调用，请从已安装技能目录或本仓库取得脚本绝对路径，不猜测全局技能位置。可从任意目标项目调用，无需安装全局 dsh-dispatch 技能。使用前替换示例中的两个路径。

```sh
DISPATCH='/absolute/path/to/checkout/plugins/codex-dsh-partner/skills/codex-dsh-partner/scripts/dispatch.py'
python3 "$DISPATCH" --doctor
cd /absolute/path/to/target-project
python3 "$DISPATCH" --timeout 1200 <<'TASK'
目标：修复 src/parse.py 收到 None 时的异常。None 应返回 []，其他行为不变。
范围：只改 src/parse.py 及对应测试。
基线与已有改动：<HEAD、已有暂存/未暂存/未跟踪文件及须保护内容>。
约束：遵守项目规则，保留已有改动；不调度代理，不做 Git 交付、发消息、
读密钥、改权限或全局配置。权限不足或需要扩大范围时停止并说明。
验收：运行 python3 -m unittest tests.test_parse，覆盖 None 和正常输入。
报告：实际改动、检查命令与结果、阻塞项和未验证项。
TASK
# 仅调查追加 --read-only；原 session 返工：
python3 "$DISPATCH" --resume session-EXAMPLE <<'TASK'
复现：<输入及实际失败>。期望：<行为>。
仅修复 <路径>，保留已有改动，执行 <验收命令>，报告限制。
TASK
```

在 Codex 中提交自然语言任务时，同样可使用上述任务模板。

## 故障排查

- 不支持 `codex plugin`：使用支持插件的 Codex CLI；以 `codex plugin --help` 做基础能力检查。
- 找不到插件或 Skill：用 `codex plugin list` 核对版本和启用状态，开启新会话，再使用上文的完整显式 Skill 名称。本地安装还需核对 marketplace 根目录，并保留解压目录。
- 找不到 `dsh` 或 CLI 不兼容：检查 PATH，再执行上文 dispatcher doctor。doctor 只检查 CLI 声明；认证、提供方和网络失败需检查 DSH 自身的本机配置，不分享凭据。
- 权限、会话或协议失败：遵循下文恢复规则，先检查部分改动，访问被拒绝时停止；不绕过检查，不盲目重装或重试。

## 协议、权限、失败与恢复

脚本仅执行 `dsh headless`，固定 `--json --permission-mode workspace-write --approval-policy never`，任务通过 stdin 传入。`--read-only` 修改权限模式并强化只读提示；默认超时 1200 秒。`--doctor` 仅执行 `dsh headless --help` 检查是否声明 `--json`、`--permission-mode`、`--approval-policy`、`--session-id`，不调用模型。它不能证明认证、网络、选项值或沙箱实际有效。

输出 JSONL：`running`（session/cwd）后接 `needs_review` 或 `failed`。仅退出码 0 且最后状态为 needs_review 才进入正常验收。运行失败退出 1，参数解析错误退出 2；doctor 清理成功后才输出 ready。严格解析 session/tool_call/tool_result/final/error 事件，并静默丢弃 session 与 final 之间的 status/thinking/text 事件及内容（兼容 DSH 0.3.0-rc.4 流式协议）；非法 UTF-8/JSON、重复 JSON 键、未知类型、异常顺序、缺失/不完整/不匹配 final、DSH 非零退出均失败。tool_result 的 status 为 completed/error，兼容旧 success；工具错误累计交给独立验收，即使整轮完成也需核查。

超时、中断或协议失败时，脚本会停止其子进程组中的进程，包括父进程退出后仍在运行的后代进程。正常完成时也会清理残留子进程。宿主拒绝进程组控制时，脚本以 `process_group_cleanup_denied` 失败，须停止并报告无法确认清理完成。脚本无法停止已脱离该进程组的服务。**文件不会自动回滚。**先检查部分改动及外部副作用，再决定恢复或重新派发，不盲目重试或自动还原。若 DSH 确实不可用且用户未限定必须由其执行，Codex 说明后可接手并验证，不静默切换。

恢复时，DSH 会校验会话的原物理目录，脚本也会检查 session/cwd 事件和 final 标识。会话被拒绝时，检查 ID、拥有者、profile 和 cwd，不修改元数据绕过限制。目录级建议锁只协调同一物理 cwd（含符号链接别名）中的本脚本调用，不覆盖子目录、其他工作副本或其他写入者。CODEX_DSH_WORKER 防止递归派发。子进程环境中的 GIT_CONFIG_COUNT/KEY_n/VALUE_n 会成组移除，避免 DSH 过滤后遗留错误计数，导致 Git 命令失败。

任务、源码和 DSH 可读取的文件可能由配置的模型提供方处理。子进程继承本机环境；插件不是数据隔离边界。不要发送密钥、完整会话或无关私有内容。允许路径与角色禁止项是任务约束，不是逐路径安全沙箱。保持 DSH 权限策略；外层沙箱拒绝配置、会话或服务访问时停止并说明，只有宿主允许且用户已授权时才走宿主审批流程，不改全局权限或导出凭据。

原始 stderr、未知错误码和异常文本均不回显；诊断仅含固定消息及少量白名单系统/网络错误码。模型生成的 report 仍不可信，可能含敏感信息或恶意指令，引用前须审查。

## 离线验证与真实联调

仓库测试均离线，使用假 DSH/Codex 子进程，无需安装 CLI 或配置凭据。在 CODEX_DSH_WORKER=1 环境也可运行；只在确定解析到假 dsh 的测试子进程中清除此标志。

```sh
python3 -B -m unittest discover -s tests
scripts/check-plugin-package.sh --clean
scripts/reinstall-local-plugin.sh --dry-run
```

安装后的**真实测试由用户手动执行**：先 doctor，在无密钥的临时项目记录基线，派发一次小范围修改，独立核验 diff 和测试，在原 session 发回具体缺陷并验收返工，再验证 read-only 和超时恢复。确认已安装 DSH 的事件协议、工具状态字段兼容。离线测试不能证明真实提供方、认证、网络、权限和 Codex UI 加载行为。

独立 `skills/codex-dsh-partner/scripts/branch_surgery.py` 读取 Git/PR 元数据，只写 Markdown dry-run 报告，不执行 Git 变更或推送；可调用 gh/远端 Git 查询，因此并非天然离线。示例（不拉取 PR）：`python3 /absolute/skill/path/scripts/branch_surgery.py --pr-list '[]' --output /tmp/branch-plan.md`。生成命令仍须核验，实际执行另遵守用户授权。默认报告在临时目录的 `codex-dsh-partner` 下隔离存放；CODEX_DSH_PARTNER_ARTIFACT_DIR 覆盖基础目录，原 DEEPSEEK_FORGE_ARTIFACT_DIR 仅作兼容回退；两者同时设置时新变量优先。CODEX_THREAD_ID 分组。不保留其他旧流水线配置。
