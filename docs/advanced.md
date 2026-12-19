# DSH Partner advanced guide

![version](https://img.shields.io/badge/version-v0.3.1-blue)

[User guide](../README.md) · [简体中文](advanced.zh-CN.md) · Python 3.9+ standard library · macOS/Linux

This page is optional. For everyday use, follow the user guide. Run repository helper and test commands from the repository root, not the docs directory.

Let Codex plan and verify your changes while local DeepSeek Harness (DSH) writes code and runs tests in a writable target project. If checks fail, Codex sends corrections back to the original DSH session. Install the plugin to get the bundled Skill, with no separate Skill copy or plugin API key needed. The GitHub marketplace, plugin and Skill retain `codex-dsh-partner`. Display name: DSH Partner, independently developed by SivanCola, unofficial and not endorsed by OpenAI or DeepSeek. The plugin does not modify global configuration. [Privacy](privacy.md) · [Support](support.md) · [Terms](terms.md) · [Submission preparation](submission.md).

## Environment checks and detailed usage

1. Prepare **macOS/Linux, Python 3.9+, Git, a Codex CLI supporting `plugin`**, and [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness). Install DSH separately, configure its provider/model authentication locally through its supported workflow, and put `dsh` on PATH. The plugin uses DSH's own authentication, so no repeat setup is needed. Run these basic checks.

   ```sh
   python3 --version
   git --version
   codex --version
   codex plugin --help
   command -v dsh
   ```

2. Install from GitHub by copying these two lines:

   ```sh
   codex plugin marketplace add SivanCola/codex-dsh-partner --ref main
   codex plugin add codex-dsh-partner@codex-dsh-partner
   ```

   Choose either `main` or a fixed version: to pin v0.3.1, replace `--ref main` with `--ref v0.3.1` in the first line. Run only the chosen variant.

3. Run `codex plugin list` and confirm `codex-dsh-partner` is enabled and shows the expected version (0.3.1 for the pinned release). Start a **new Codex session** in your target project, then send a request:

   ```text
   Use DSH Partner to fix the crash when src/parse.py receives None and add a regression test.
   ```

   Or explicitly select the bundled Skill:

   ```text
   $codex-dsh-partner:codex-dsh-partner Fix the crash when src/parse.py receives None. Return [] for None and preserve other behavior. Change only src/parse.py and its tests, preserve existing edits, and run python3 -m unittest tests.test_parse. Report changes, check results and anything unverified.
   ```

Implicit skill selection is enabled for requests clearly selecting DSH or its implementation/review workflow. Ordinary development requests are not all taken over by default. Use the full plugin-qualified name above when needed. Explicit selection retains full authorized implementation, verification and same-session correction capabilities.

The task text, source code and other files DSH can read may be processed by its configured model provider. Send only the context needed for the task. Exclude secrets, whole conversations and unrelated private data. See the permission and recovery boundaries below.

## Selection and pre-dispatch disclosure

No rule edits are required. Before dispatch, explain the target project and allowed write paths, and that DSH's configured provider may process the task, code and accessible files. If the provider is unknown, say so without reading credentials. Respect prohibitions on writing, delegation and external processing. Pure Q&A, planning/review alone, Git delivery alone and direct-implementation requests do not automatically dispatch. The plugin never writes project or user rules; if you previously created a default dispatch rule, review it for conflicts and avoid duplicate dispatch.

## Optional local installation and upgrades

For a ZIP installation, download [codex-dsh-partner-0.3.1.zip](https://github.com/SivanCola/codex-dsh-partner/releases/download/v0.3.1/codex-dsh-partner-0.3.1.zip), extract it to a stable location, and open a terminal in the extracted **root containing `.agents/plugins/marketplace.json`**. Run:

```sh
codex plugin marketplace add "$PWD"
codex plugin add codex-dsh-partner@codex-dsh-partner
```

Keep that directory in place as the local marketplace source. Confirm version and enabled status with `codex plugin list`, then start a new session.

<details>
<summary>For plugin developers: reinstall a local source checkout</summary>

ZIP users can use the installation commands above. When developing the plugin in a source checkout, use the repository helper to refresh registration and cached files after edits.

```sh
scripts/reinstall-local-plugin.sh --dry-run
# Optional: use a separate Codex home for local installation
mkdir -p /absolute/path/to/codex-home
CODEX_HOME=/absolute/path/to/codex-home scripts/reinstall-local-plugin.sh
```

The installer is executable and honors CODEX_HOME, creating it if absent during actual installation. It checks the package, refreshes the local marketplace, reinstalls and verifies cache contents. `--dry-run` creates nothing and invokes no Codex. `--no-clean` skips bytecode cleanup. Cleanup rejects symlink roots or entries and unexpected content. It only removes regular .pyc files and empty __pycache__ directories. Installation changes that Codex home's plugin registration and cache. Only the exact unconfigured-marketplace error on first installation is ignored. Other CLI failures stop the installer. Start a new Codex session afterward.

</details>

**Migrating from deepseek-forge:** install the new identity above and update project rules to `$codex-dsh-partner:codex-dsh-partner`. Keep only one default dispatch rule across the old plugin, this plugin and global dsh-dispatch. After switching, you may manually remove the old plugin and marketplace; the installer does not remove them:

```sh
# Optional manual cleanup after migration
codex plugin remove deepseek-forge@deepseek-forge
codex plugin marketplace remove deepseek-forge
```

**Upgrading from 0.2.** API patch generation, patch application loops, MCP tools and their configuration have been removed. Existing tasks must use the new skill. Old tool names and API/loop environment settings no longer work. No Claude integration is provided. The standalone branch planner remains. Remove any obsolete external API/MCP configuration you previously added. No separate credentials are needed for this plugin.

## Default scope and responsibilities

When actively selected, this skill handles authorized project development: features, fixes, refactors, meaningful tests and project documentation edits, including original-session revisions. It does not make itself the default for every development task. Pure questions, planning/review alone, Git delivery alone, requests for Codex to implement personally, or prohibitions on external model processing do not automatically dispatch.

1. Codex checks project rules, allowed data, allowed paths and acceptance criteria. Record HEAD, staged/unstaged changes and untracked files before dispatch. Preserve existing edits, especially overlapping changes; isolate work when necessary and avoid concurrent writers.
2. Give DSH the minimum sufficient task. DSH implements and runs requested checks, stopping on permission/scope problems. It must not dispatch agents, stage/commit/switch branches/push/publish/send messages/read secrets/change permissions or global settings.
3. Codex checks the actual diff, staged area and untracked files against the original baseline, reviews code and independently runs appropriate acceptance checks. A model report is evidence to investigate, not proof of success.
4. Send defects, repro inputs, expected behavior and allowed fixes back with `--resume session-…` **from the original cwd**. Independently accept each revision. Codex alone handles explicitly authorized Git delivery and external communication.

## Advanced usage: call the dispatcher directly

For everyday use, ask Codex as shown in the [user guide](../README.md). You do not need to run scripts manually. For direct use, obtain the absolute script path from the installed skill directory or this checkout. It works from any target project without a global skill installation. Replace both example paths below.

```sh
DISPATCH='/absolute/path/to/checkout/plugins/codex-dsh-partner/skills/codex-dsh-partner/scripts/dispatch.py'
python3 "$DISPATCH" --doctor
cd /absolute/path/to/target-project
python3 "$DISPATCH" --timeout 1200 <<'TASK'
Goal: fix None input in src/parse.py. Return [], preserving other behavior.
Allowed paths: src/parse.py and its tests only.
Baseline/existing edits: <HEAD and protected staged, unstaged and untracked work>.
Constraints: follow project rules; preserve edits; no agents, Git delivery, messages,
secrets, permission changes or global configuration. Stop if scope/permission is insufficient.
Acceptance: python3 -m unittest tests.test_parse. Cover None and normal input.
Report actual changes, commands/results, blockers and unverified behavior.
TASK
# Investigation only: add --read-only. For corrections:
python3 "$DISPATCH" --resume session-EXAMPLE <<'TASK'
Repro: <input and observed failure>. Expected: <behavior>.
Fix only <paths>; preserve existing edits; run <acceptance checks>; report limitations.
TASK
```

The same task template applies to natural language requests in Codex.

## Troubleshooting

- `codex plugin` unavailable: use a Codex CLI version supporting plugins; `codex plugin --help` is the basic capability check.
- Plugin or Skill missing: check version and enabled status with `codex plugin list`, start a new session, then use the full explicit Skill name shown above. For local installs, check the marketplace root and keep the extracted directory in place.
- `dsh` missing or incompatible: check PATH, then run the dispatcher doctor shown above. Doctor checks CLI declarations only; authentication, provider and network failures require checking DSH's own local setup without sharing credentials.
- Permission, session or protocol failure: follow the recovery rules below, inspect partial changes, and stop if access is denied. Do not bypass checks or blindly reinstall/retry.

## Protocol, permissions and recovery

The dispatcher executes only `dsh headless`, with `--json --permission-mode workspace-write --approval-policy never`, task on stdin. `--read-only` changes permission mode and reinforces the prompt. Default timeout is 1200 seconds. `--doctor` only runs `dsh headless --help` and checks declarations for `--json`, `--permission-mode`, `--approval-policy`, `--session-id`; no model is called. It does not prove authentication, network, accepted option values or sandbox enforcement.

JSONL output is `running` (session/cwd) followed by `needs_review`, or `failed`. Only exit 0 plus `needs_review` enters normal acceptance. Failures exit 1; CLI parse errors exit 2. Doctor reports `ready` only after cleanup succeeds. The parser accepts session/tool_call/tool_result/final/error events and silently discards status/thinking/text events between session and final, including their content (DSH 0.3.0-rc.4 streaming protocol). Invalid UTF-8/JSON, duplicate keys, unknown events, sequence violations, missing/mismatched/incomplete final reports or nonzero DSH exit fail closed. Tool results use completed/error (legacy success is accepted); tool errors are counted for independent review, even if the turn completes.

On timeout, interruption or protocol failure, the dispatcher stops processes in its child process group, including descendants left running after their parent exits. It also cleans up remaining child processes on normal completion. If the host denies group control, it fails with `process_group_cleanup_denied`. Stop and report that process cleanup could not be confirmed. The script cannot stop services that have detached from the group. **Files are not rolled back.** Inspect partial changes and external effects before deciding to resume or start again. Never blindly retry or auto-revert. If DSH is unavailable and the user did not require it, Codex may explain and take over, with independent verification. Never silently switch executors.

Resume requires DSH's original physical directory and matching session/cwd events. For rejected sessions, check ID, owner, profile and cwd; do not rewrite metadata to bypass checks. An advisory directory lock coordinates only this script's calls in the same physical cwd (including symlink aliases), not subdirectories, other worktrees or other writers. Recursive dispatch is rejected via CODEX_DSH_WORKER. Indexed GIT_CONFIG_COUNT/KEY_n/VALUE_n variables are removed together in the child environment to avoid broken Git commands after DSH filtering.

Tasks, source and files DSH can read may be processed by the configured model provider. DSH inherits the local environment; the plugin is not a data isolation boundary. Do not send secrets, whole conversations or unrelated private content. Allowed file paths and role instructions are task constraints, not a per-path security sandbox. Keep DSH permissions intact. If an outer sandbox denies profile/session/service access, stop and report; only use a host approval process when permitted and authorized, never weaken global permissions or export credentials.

Raw stderr, arbitrary error codes and exception text are suppressed. Diagnostics expose only fixed messages and a short allowlist of OS/network codes. The model's final `report` remains untrusted and may contain sensitive text; review before quoting it.

## Verification and real integration

All repository tests are offline and use fake DSH/Codex processes; no installed CLI or credentials are needed. Tests also run under CODEX_DSH_WORKER=1; only test children guaranteed to resolve the fake dsh have that marker cleared.

```sh
python3 -B -m unittest discover -s tests
scripts/check-plugin-package.sh --clean
scripts/reinstall-local-plugin.sh --dry-run
python3 -B scripts/build_submission.py --output /absolute/existing/directory/dsh-partner-0.3.1-submission.zip
python3 -B scripts/build_submission.py --verify /absolute/existing/directory/dsh-partner-0.3.1-submission.zip
```

The offline builder refuses existing outputs and symlink paths; use a real existing directory outside the plugin. It produces a deterministic plugin-only ZIP using `dsh-partner` for the submission ID, Skill directory/name and qualified invocation; GitHub URLs, compatibility environment variables and all runtime Python scripts remain unchanged. `--verify` compares bounded candidate bytes exactly with a standard ZIP independently generated from the current checkout, without parsing, extracting or executing the candidate. It requires the corresponding version's checkout and proves only exact agreement with that source, not provenance, script safety or official approval. Do not treat an external ZIP as a trusted source. This review artifact and the GitHub installation ZIP cannot be interchanged. See [submission instructions](submission.md) for downloads and review steps.

For **manual real integration** after installation and separate authorization: run doctor, use a disposable project with no secrets, record its baseline, dispatch a small bounded edit, verify diff/tests independently, request a correction in the same session, and exercise `--read-only` and timeout recovery. Confirm the installed DSH's event protocol and tool status fields match. Real provider/auth/network/permission behavior and Codex UI loading are not proved by offline tests.

The independent `skills/codex-dsh-partner/scripts/branch_surgery.py` reads Git/PR metadata and writes a Markdown dry-run plan. It never mutates Git or pushes; it may query gh/remote Git and is not inherently offline. Example (no PR fetch): `python3 /absolute/skill/path/scripts/branch_surgery.py --pr-list '[]' --output /tmp/branch-plan.md`. Review generated commands before any separately authorized execution. Default reports use isolated temporary paths under `codex-dsh-partner`; CODEX_DSH_PARTNER_ARTIFACT_DIR overrides the base, with DEEPSEEK_FORGE_ARTIFACT_DIR as a compatibility fallback only. When both are set, the new variable takes priority. CODEX_THREAD_ID groups reports. No other legacy pipeline configuration is retained.
