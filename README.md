# Codex DSH Partner

![version](https://img.shields.io/badge/version-v0.3.0-blue)

[简体中文](README.zh-CN.md)

After installation, let DeepSeek Harness write code and run tests in Codex, with Codex handling planning and verification. No extra plugin setup is needed.

## Install

You need macOS/Linux, Git, Python 3.9+, a Codex CLI supporting plugins, and [DeepSeek Harness (DSH)](https://github.com/deepseek-ai/deepseek-harness) configured and working locally with `dsh` on PATH.

Run these two lines to install from GitHub.

```sh
codex plugin marketplace add SivanCola/codex-dsh-partner --ref main
codex plugin add codex-dsh-partner@codex-dsh-partner
```

To pin v0.3.0, replace `--ref main` with `--ref v0.3.0` in the first line. Choose either main or the fixed version.

Start a **new Codex session** in your project and mention Codex DSH Partner in your request.

```text
Use Codex DSH Partner to fix the crash when src/parse.py receives None and add a regression test.
```

The plugin includes its Skill and uses DSH's own authentication. You do not need to copy a Skill, edit AGENTS.md, configure a separate plugin API key or run scripts.

## What happens

Codex plans the task, DSH writes code and runs tests, and Codex independently reviews the changes and verifies the result. If checks fail, Codex sends corrections back to the original DSH session.

Task text, source code and other files DSH can read may be processed by its configured model provider. Share only the context needed for the task, without secrets, whole conversations or unrelated private data.

Optionally, use `codex plugin list` to check the version and enabled status. A pinned installation should show 0.3.0.

Automatic Skill selection is not guaranteed. If it is not selected, you can ask explicitly.

```text
$codex-dsh-partner:codex-dsh-partner Fix the crash when src/parse.py receives None and add a regression test.
```

## Optional ZIP installation

Download [codex-dsh-partner-0.3.0.zip](https://github.com/SivanCola/codex-dsh-partner/releases/download/v0.3.0/codex-dsh-partner-0.3.0.zip) and extract it to a stable location. In the extracted root containing `.agents/plugins/marketplace.json`, run these two lines.

```sh
codex plugin marketplace add "$PWD"
codex plugin add codex-dsh-partner@codex-dsh-partner
```

Keep that directory in place and start a new Codex session.

If you used deepseek-forge, install this plugin and update any existing rules to `$codex-dsh-partner:codex-dsh-partner`. Keep only one default dispatch rule. The old plugin is not removed automatically.

[Advanced guide](docs/advanced.md)
