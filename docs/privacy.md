# Privacy / 隐私说明

## English

DSH Partner is independent MIT software by SivanCola. It has no separate backend, telemetry, analytics, developer-operated account database or automatic reporting endpoint. Installing it does not send project contents to the developer. It is not a data isolation boundary.

**Data flow and purpose.** Codex uses the request and project context to plan and review work. On an authorized dispatch, the local Python dispatcher sends the scoped task through stdin to `dsh headless` in the target project. DSH inherits the local process environment (with the dispatcher's documented Git environment filtering) and uses its existing model/provider/authentication configuration. Task text, source code, tool inputs/results and files DSH can access may be processed by that provider to implement, test and revise the task. A local executor does not mean offline model processing. Before dispatch, Codex explains intended writes and provider processing; if the provider is unknown, it says so without reading credentials. Writing, delegation and external-processing restrictions must be respected.

**Recipients.** Data may be accessible to the local user and tools, the Codex host and its service providers under their policies, DSH and its configured upstream providers under their policies, and anyone to whom you deliberately share outputs. The plugin does not operate those services or set their retention. Do not send secrets, whole conversations or unrelated private files. Sandbox access depends on the host and DSH policies; a list of allowed paths in a task is not a per-path sandbox.

Personal information may include usernames in paths, Git author information, issue account identifiers and names in user-provided text, only when that information is actually provided or accessed during the task or support request.

**Local storage and retention.** The dispatcher keeps task/event data in process memory, emits session identifiers, status and the final model report to the invoking host, and temporarily spools subprocess stderr using Python `TemporaryFile`. Doctor similarly spools help output temporarily. These temporary handles close when their context exits; the OS manages temporary file removal. Abrupt termination, OS behavior and backups may affect recovery or cleanup; no secure-erasure guarantee or fixed retention period is offered. Streaming status/thinking/text content is not forwarded. Raw stderr and arbitrary exception text are suppressed, but the final report may still contain sensitive content.

Project edits, generated tests and other worker-created files remain in the working tree until you remove them; failure does not roll them back. The optional branch planner writes Markdown reports to an explicit output or an isolated system-temporary path under `codex-dsh-partner` (overridable by `CODEX_DSH_PARTNER_ARTIFACT_DIR`, with legacy fallback). Those reports are not automatically deleted by the plugin. Codex and DSH may retain conversations, sessions, logs and caches separately; upstream provider retention depends on the provider, account and settings.

**Controls and deletion.** Limit context and accessible files before dispatch, choose read-only investigation, decline delegation or external processing, and disable/uninstall the plugin to prevent future use. Review and delete working-tree artifacts and branch reports yourself after checking what must be preserved; uninstalling does not remove them. Manage Codex/DSH sessions and upstream data through each product's supported deletion/account controls and policies. Removing local files does not delete remote copies or backups. Do not weaken permissions or export credentials to troubleshoot.

**Optional GitHub access and support.** The branch planner can use `gh` and remote Git metadata to inspect branches/PRs; those requests go to the configured GitHub/Git remote, using your existing authentication. `--pr-list '[]'` avoids fetching PR lists but is not a guarantee that all Git metadata operations are offline. Support is via [public GitHub Issues](https://github.com/SivanCola/codex-dsh-partner/issues/new), only when you choose to post. Public issue content is received by GitHub, maintainers and public readers and follows GitHub's retention/deletion controls. Post only redacted reproductions; never post credentials or private code. Ask through that entry point about documentation without including sensitive data. There is no separate private support inbox advertised here.

Related policies: [OpenAI privacy](https://openai.com/policies/privacy-policy/), [DSH project](https://github.com/deepseek-ai/deepseek-harness), [GitHub privacy](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). Check your actual DSH provider's current policy and your Codex account settings. [Terms](terms.md) · [Support](support.md).

## 中文

DSH Partner 是 SivanCola 独立开发的 MIT 软件，没有独立后台、遥测、统计、开发者运营的账户数据库或自动上报接口。安装不会把项目内容发给开发者；插件也不是数据隔离边界。

**数据流与目的。** Codex 使用请求和项目上下文进行规划与审查。获准派发时，本机 Python 调度器在目标项目内通过 stdin 把限定范围任务交给 `dsh headless`。DSH 继承本机进程环境（调度器按文档过滤成组 Git 环境变量），沿用已有模型、提供方和认证配置。任务、源码、工具输入输出及 DSH 可访问文件可能由该提供方处理，用于实现、测试和返工。本机执行不等于模型离线处理。派发前 Codex 说明写入范围及提供方处理；提供方未知时应说明，不读取凭据来识别。用户禁止写入、派发或外发时必须遵守。

**接收人。** 数据可能由本机用户和工具、Codex 宿主及其服务提供者、DSH 及配置的上游提供方，以及你主动分享输出的对象接收，各自适用其政策。插件不运营这些服务，也不规定其保留期限。不要发送密钥、完整会话或无关私有文件。实际访问边界取决于宿主和 DSH 策略，任务允许路径不是逐路径沙箱。

可能涉及的个人信息包括路径中的用户名、Git 作者信息、工单账号标识和用户文本中的姓名，仅限任务或支持请求中确实提供或被访问的信息。

**本地存储和保留。** 调度器在进程内存处理任务与事件，向宿主输出会话标识、状态和模型最终报告，用 Python `TemporaryFile` 临时保存子进程 stderr；doctor 同样临时保存帮助输出。上下文退出时关闭句柄，由系统管理临时文件移除。异常终止、系统行为和备份可能影响清理或恢复；不承诺安全擦除或固定天数。流式 status/thinking/text 内容不透传，原始 stderr 和任意异常文本不回显，但最终报告仍可能含敏感内容。

项目改动、测试及执行器生成文件会留在工作树，直到你自行移除；失败不回滚。可选分支规划器将 Markdown 报告写到指定路径，或系统临时目录中 `codex-dsh-partner` 下的隔离路径（可用 `CODEX_DSH_PARTNER_ARTIFACT_DIR` 覆盖，保留旧变量回退）；插件不自动删除这些报告。Codex、DSH 可分别保存会话、日志、缓存，上游留存由提供方、账户和设置决定。

**控制与删除。** 派发前缩小上下文和可访问范围，可选择只读调查、拒绝派发或外发，禁用或卸载插件以停止后续使用。确认需要保留的内容后，自行删除工作树产物及分支报告，卸载不会代删。Codex/DSH 会话和上游数据应通过各产品支持的账户、删除功能和政策管理；删除本地文件不等于删除远端副本或备份。排障不要放宽权限或导出凭据。

**可选 GitHub 与支持。** 分支规划器可以用 `gh` 和远端 Git 元数据查询分支/PR，请求会到已配置的 GitHub/Git 远端，沿用已有认证。`--pr-list '[]'` 避免抓取 PR 列表，不保证所有 Git 元数据操作离线。[GitHub Issues](https://github.com/SivanCola/codex-dsh-partner/issues/new) 是公开支持入口，仅在你主动发帖时共享内容；GitHub、维护者和公众可读取，并适用 GitHub 的保留及删除控制。只提交脱敏复现，密钥和私有代码不要贴公开帖。文档问题可通过该入口咨询，不附敏感信息；本项目未提供另一个私密支持邮箱。

相关政策：[OpenAI 隐私](https://openai.com/policies/privacy-policy/)、[DSH 项目](https://github.com/deepseek-ai/deepseek-harness)、[GitHub 隐私](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement)。另请检查实际 DSH 提供方的现行政策与 Codex 账户设置。[条款](terms.md) · [支持](support.md)。
