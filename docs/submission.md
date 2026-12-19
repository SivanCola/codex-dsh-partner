# Directory submission / 目录提交

## English

DSH Partner v0.3.1 is independently developed by **SivanCola**, category **Developer Tools**, license **MIT**. It is unofficial and not endorsed by OpenAI or DeepSeek. Directory status is determined by the official page; these local tools do not submit or publish a plugin.

Listing title: **DSH Partner**. Subtitle: **Local coding with review**. Description: DSH modifies files in your writable project for scoped coding, fixes and tests; Codex plans, independently verifies, and requests corrections in the original session. Requires macOS/Linux, Python 3.9+ and DSH installed and configured on your computer. Code, tasks and accessible files may be sent to the configured model provider. No global configuration changes.

Website: https://github.com/SivanCola/codex-dsh-partner

[Support](https://github.com/SivanCola/codex-dsh-partner/blob/main/docs/support.md) · [Privacy](https://github.com/SivanCola/codex-dsh-partner/blob/main/docs/privacy.md) · [Terms](https://github.com/SivanCola/codex-dsh-partner/blob/main/docs/terms.md) · [Public support issues, redacted content only](https://github.com/SivanCola/codex-dsh-partner/issues/new)

### Choose the correct ZIP

- [codex-dsh-partner-0.3.1.zip](https://github.com/SivanCola/codex-dsh-partner/releases/download/v0.3.1/codex-dsh-partner-0.3.1.zip): GitHub installation package, containing `.agents/plugins/marketplace.json` and `plugins/codex-dsh-partner/`. Follow the [user guide](../README.md) to install.
- [dsh-partner-0.3.1-submission.zip](https://github.com/SivanCola/codex-dsh-partner/releases/download/v0.3.1/dsh-partner-0.3.1-submission.zip): directory review package. Its root contains `.codex-plugin/plugin.json`, `assets/`, `skills/dsh-partner/` and `LICENSE`, without a wrapper directory, marketplace, developer files or cache. **These two packages cannot be interchanged.**

The review package uses `dsh-partner` as plugin ID, Skill directory/frontmatter name and `$dsh-partner:dsh-partner` as its qualified invocation. Only these metadata references and Skill paths are converted. GitHub repository/policy links retain `codex-dsh-partner`. Runtime Python scripts, compatibility environment variables, runtime report directory names and original PNGs remain unchanged.

The translation structure is `extensions` → `com.openai` → `publication` → `translations` → `zh-CN`, containing only `subtitle` and `description`. `release_notes` is a sibling of `translations`; `requires_local_executor: true` stays at the manifest root. The dotted key `com.openai.publication` is invalid. Description fields must be nonempty strings of at most 4000 characters; raw string lengths apply to all limits.

### Offline build and strict verification

Use the corresponding version's checkout with Python 3.9+ standard library, from the repository root:

```sh
python3 -B -m unittest tests.test_submission tests.test_plugin_package
scripts/check-plugin-package.sh
python3 -B scripts/build_submission.py --output /absolute/existing/directory/dsh-partner-0.3.1-submission.zip
python3 -B scripts/build_submission.py --verify /absolute/existing/directory/dsh-partner-0.3.1-submission.zip
git diff --check
```

The output parent must exist; existing files, symlink path components and outputs inside the plugin are rejected. Use real paths, such as `/private/tmp` on macOS. Fixed order, timestamps, modes and uncompressed storage produce deterministic bytes. `--verify` reads candidate bytes with a size limit and compares them exactly with the standard ZIP independently generated from the current checkout. It does not parse, extract or execute the external ZIP. Any content/metadata difference, even a syntactically valid script comment, is rejected, as are duplicates, hidden payloads, traversal and extra prefixes/suffixes. It proves only agreement with the current checkout, not provenance, script safety or official approval. Use the matching version's trusted checkout; an external ZIP is not a trusted basis for verification. `--clean` remains an explicit source-package cleanup option; tests use clean temporary copies without modifying host caches.

### Portal procedure

1. Sign in at https://platform.openai.com/plugins, select the intended organization and project, complete identity verification, and confirm you are an organization owner or have **Apps Management Write** permission.
2. Choose **Upload new or existing plugin** and upload **dsh-partner-0.3.1-submission.zip**, not the GitHub installation ZIP.
3. Confirm **Skills only** and **Desktop only**, inspect the **Metadata & Skills** scans and resolve reported issues. If local-executor fields or desktop-only eligibility are rejected, contact your OpenAI representative to confirm organization access and supported fields. This Skill-only project's eligibility is separate from any local MCP pre-approval process; do not add MCP or alter permissions to bypass eligibility.
4. The submitting individual or organization must review the policies and confirm its own compliance, ownership, privacy disclosures and applicable terms. Check links, actual UI/Skill loading, icon originality/clarity and brand guidance. Offline tests do not perform these official checks.
5. Select **Submit for review**, address reviewer feedback, and only after approval select **Publish plugin**. Follow the actual portal's current requirements; this document does not assert that review has occurred.

### Review reminders and reproducible scenarios

Automated positives cover deterministic builds, both manifest identities/translation hierarchy, unchanged scripts, fake GitHub installation/cache checks and dynamic versions. Negatives cover the old dotted extension key, blank/wrong-type/oversized descriptions and padded lengths, icon corruption, unexpected files, ZIP content/metadata changes, duplicate members, paths, symlinks and overwrites. An unchanged repack must match before each targeted mutation; a script with `# unexpected edit` must fail verification. Tests use synthetic data and fake DSH/Codex, without real credentials or provider calls.

For an authorized manual positive, use a disposable synthetic project with a `parse(None)` crash. Request “Use DSH Partner to return [], changing only parse.py and its test.” Confirm write/provider disclosure, baseline preservation, independent checks and correction in the original session/cwd. Manual negatives: explanation only, prohibited delegation/external processing, direct Codex implementation and unrelated questions should not dispatch. Separately test read-only, denied writes, unknown provider, missing dsh, timeout and rejected resume without escalation, automatic rollback or unauthorized Git delivery. Never post raw session logs; record real Codex/DSH/provider versions and outcomes separately.

Official references: [Submission](https://developers.openai.com/plugins/deploy/submission) · [Desktop-only](https://developers.openai.com/plugins/deploy/desktop-only) · [Plugin guidelines](https://developers.openai.com/plugins/plugin-guidelines) · [OpenAI brand](https://openai.com/brand/) · [Portal](https://platform.openai.com/plugins).

## 中文

DSH Partner v0.3.1 由 **SivanCola** 独立开发，类别 **Developer Tools**，许可 **MIT**，非官方，未经 OpenAI 或 DeepSeek 背书。目录状态以官方页面为准，本地工具不在线提交或发布。

展示名 **DSH Partner**，副标题 **本机编程，独立验收**。中文描述：DSH 会在可写项目中修改文件，执行限定范围的编程、修复和测试；Codex 规划、独立验收，并在原会话返工。需要 macOS/Linux、Python 3.9+，用户须在本机安装并配置 DSH。代码、任务及可访问文件可能交给配置的模型提供方处理，不改全局配置。网站、政策、支持链接见上方，公开工单只提交脱敏内容。

### 选择正确的 ZIP

- [codex-dsh-partner-0.3.1.zip](https://github.com/SivanCola/codex-dsh-partner/releases/download/v0.3.1/codex-dsh-partner-0.3.1.zip)：GitHub 安装包，含 `.agents/plugins/marketplace.json` 和 `plugins/codex-dsh-partner/`，按[用户指南](../README.zh-CN.md)安装。
- [dsh-partner-0.3.1-submission.zip](https://github.com/SivanCola/codex-dsh-partner/releases/download/v0.3.1/dsh-partner-0.3.1-submission.zip)：目录审核包，根目录直接为 `.codex-plugin/plugin.json`、`assets/`、`skills/dsh-partner/` 和 `LICENSE`，无外层目录、marketplace、开发文件或缓存。**两包不可混用。**

审核包 ID、技能目录/frontmatter 短名为 `dsh-partner`，限定调用为 `$dsh-partner:dsh-partner`；仅精确转换这些元数据引用和技能路径。GitHub 仓库及政策链接保留 `codex-dsh-partner`。真实 Python 运行脚本、兼容环境变量、运行时报告目录名和原创 PNG 保持原样。

翻译层级为 `extensions` → `com.openai` → `publication` → `translations` → `zh-CN`，中文仅含 `subtitle` 和 `description`；`release_notes` 与 `translations` 同级，`requires_local_executor: true` 仍在清单顶层。错误单键 `com.openai.publication` 会被拒绝。三个描述字段均须为非空字符串且不超过 4000 字符，所有长度上限按原始字符串计算。

### 离线构建与严格校验

在对应版本 checkout 的仓库根目录执行上方命令，仅需 Python 3.9+ 标准库。输出父目录须存在，拒绝已有文件、链接路径及插件目录内输出；macOS 临时路径用真实目录 `/private/tmp`。固定顺序、时间戳、模式和不压缩存储保证确定性。

`--verify` 有界读取候选字节，与当前 checkout 独立生成的标准 ZIP 完全比较，不解析、解压或执行外来 ZIP。即使脚本只是新增语法合法注释，或仅元数据改变，也会拒绝；同样拒绝重复成员、藏匿内容、路径越界和前后缀。它只证明与当前 checkout 一致，不证明来源、脚本安全或官方批准。须使用对应版本的可信 checkout，不能拿外来 ZIP 作为可信依据。`--clean` 仍是显式的源码包清理选项；测试使用干净临时副本，不清理宿主缓存。

### 门户流程

1. 登录 https://platform.openai.com/plugins，选择目标组织和项目，完成身份验证，确认自己是组织 owner 或具有 **Apps Management Write** 权限。
2. 选择 **Upload new or existing plugin**，上传 **dsh-partner-0.3.1-submission.zip**，不要上传 GitHub 安装包。
3. 核对 **Skills only**、**Desktop only** 和 **Metadata & Skills** 扫描结果并修复问题。若本地执行字段或桌面资格被拒，联系 OpenAI 代表确认组织准入与支持字段。本项目为纯 Skill，其准入与本机 MCP 的预先准入流程分开，不添加 MCP、不改权限来绕过资格要求。
4. 提交主体自行审阅政策，确认合规、所有权、隐私披露及适用条款；检查链接、真实 UI/技能加载、图标原创性、小尺寸可读性与品牌指南。离线测试不代替这些官方检查。
5. 选择 **Submit for review**，处理审核反馈，获批后再选择 **Publish plugin**。以门户现行要求为准，本文不表示已经过官方审核。

### 审核助记和复现场景

自动正例覆盖确定性构建、两种清单 ID/翻译层级、脚本原样保留、模拟 GitHub 安装/缓存及动态版本。反例覆盖旧点号单键、空白/错误类型/超长和空格填充字段、图标损坏、意外文件、ZIP 内容/属性篡改、重复、路径、链接和覆盖。先确认未变异重打包字节一致，再单点变异；给脚本追加 `# unexpected edit` 必须校验失败。测试仅用合成数据和假 DSH/Codex，不用真实密钥或提供方。

人工正例须另获授权：在临时合成项目制造 `parse(None)` 异常，请求“请用 DSH Partner 让 None 返回 []，只改 parse.py 及测试”，确认写入/提供方告知、基线保护、独立验收和原 session/cwd 返工。反例为仅解释、禁止派发/外发、由 Codex 亲自实现及无关问答，均不应擅自派发；另测只读、禁止写入、未知提供方、dsh 缺失、超时、恢复被拒，不提权、不自动回滚、不越权 Git 交付。不要公开原始会话日志，真实 Codex/DSH/提供方版本和结果单独记录。

官方链接：[提交](https://developers.openai.com/plugins/deploy/submission) · [仅桌面](https://developers.openai.com/plugins/deploy/desktop-only) · [插件指南](https://developers.openai.com/plugins/plugin-guidelines) · [品牌](https://openai.com/brand/) · [门户](https://platform.openai.com/plugins)。
