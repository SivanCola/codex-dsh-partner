# DSH Partner

<img src="plugins/codex-dsh-partner/assets/logo.png" width="72" alt="DSH Partner">

![version](https://img.shields.io/badge/version-v0.3.1-blue)

[简体中文](README.zh-CN.md)

Ask local DeepSeek Harness (DSH) to modify files in your writable project for scoped coding tasks and tests. Codex plans, independently reviews and verifies the changes, and sends corrections to the original DSH session. Developed independently by **SivanCola**; unofficial, with no endorsement by OpenAI or DeepSeek.

## Install from GitHub

Requires macOS/Linux, Git, Python 3.9+, a Codex CLI with plugin support, a writable target project, and [DSH](https://github.com/deepseek-ai/deepseek-harness) already installed and configured locally with `dsh` on PATH.

```sh
codex plugin marketplace add SivanCola/codex-dsh-partner --ref main
codex plugin add codex-dsh-partner@codex-dsh-partner
```

The GitHub marketplace, installation ID, Skill name and directory remain `codex-dsh-partner` for compatibility. To pin v0.3.1, replace `--ref main` with `--ref v0.3.1`. Start a **new Codex session** in your project:

```text
Use DSH Partner to fix the crash when src/parse.py receives None and add a regression test.
```

If needed, select the Skill explicitly:

```text
$codex-dsh-partner:codex-dsh-partner Fix the None crash in src/parse.py and test the result.
```

No rule edits, global configuration changes, separate plugin API key or manual script execution are needed. DSH uses its existing provider configuration. Before dispatch, Codex explains the intended project writes and that task text, code and accessible files may be processed by that provider. User restrictions on writing, delegation or external processing take priority. The Skill does not automatically take over every development request.

## Download and local installation

Download [codex-dsh-partner-0.3.1.zip](https://github.com/SivanCola/codex-dsh-partner/releases/download/v0.3.1/codex-dsh-partner-0.3.1.zip) and extract it to a stable location. From the extracted root containing `.agents/plugins/marketplace.json`, run:

```sh
codex plugin marketplace add "$PWD"
codex plugin add codex-dsh-partner@codex-dsh-partner
```

Keep that directory. Check the enabled version with `codex plugin list` (0.3.1 for this release), then start a new session.

The separate `dsh-partner-0.3.1-submission.zip` is for directory review only; see [submission instructions](docs/submission.md).

[Privacy](docs/privacy.md) · [Support](docs/support.md) · [Terms](docs/terms.md) · [MIT license](LICENSE) · [Advanced guide](docs/advanced.md)

Support: [GitHub Issues](https://github.com/SivanCola/codex-dsh-partner/issues/new). Post only redacted examples; never put secrets or private code in public issues. Codex, DSH and upstream providers apply their own policies. See the privacy notice for local files, sessions and deletion controls.
