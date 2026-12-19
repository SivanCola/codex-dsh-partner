#!/usr/bin/env bash
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MARKETPLACE_NAME="${MARKETPLACE_NAME:-codex-dsh-partner}"
PLUGIN_SELECTOR="${PLUGIN_SELECTOR:-codex-dsh-partner@codex-dsh-partner}"
CODEX_HOME_DIR="${CODEX_HOME:-${HOME}/.codex}"
DRY_RUN=0
CLEAN_PACKAGE=1
while [[ $# -gt 0 ]]; do
  case "$1" in
    -n|--dry-run) DRY_RUN=1 ;;
    --no-clean) CLEAN_PACKAGE=0 ;;
    -h|--help)
      printf '%s\n' 'Usage: scripts/reinstall-local-plugin.sh [--dry-run] [--no-clean]' \
        'Uses CODEX_HOME; dry-run prints actions without invoking Codex or changing files.'
      exit 0 ;;
    *) printf '%s\n' 'Error: unknown argument' >&2; exit 2 ;;
  esac
  shift
done
PLUGIN_VERSION="$(python3 -B - "${REPO_ROOT}/plugins/codex-dsh-partner/.codex-plugin/plugin.json" <<'PY'
import json
import sys
with open(sys.argv[1], encoding='utf-8') as stream:
    print(json.load(stream)['version'])
PY
)"
printf '[codex-dsh-partner] Source: %s\n[codex-dsh-partner] CODEX_HOME: %s\n' "${REPO_ROOT}" "${CODEX_HOME_DIR}"
if [[ "${DRY_RUN}" -eq 1 ]]; then
  printf 'Would validate the skill-only package, refresh the local marketplace and reinstall codex-dsh-partner %s.\n' "${PLUGIN_VERSION}"
  printf 'Cleanup bytecode: %s\nMarketplace: %s\nPlugin: %s\n' "${CLEAN_PACKAGE}" "${MARKETPLACE_NAME}" "${PLUGIN_SELECTOR}"
  printf '%s\n' 'Dry run complete. No files or Codex config were changed.'
  exit 0
fi
if [[ "${CLEAN_PACKAGE}" -eq 1 ]]; then
  "${REPO_ROOT}/scripts/check-plugin-package.sh" --clean
else
  "${REPO_ROOT}/scripts/check-plugin-package.sh"
fi
export CODEX_HOME="${CODEX_HOME_DIR}"
mkdir -p -- "${CODEX_HOME_DIR}"
# Only this exact first-install diagnostic may be ignored; all other errors stop.
if REMOVE_OUTPUT="$(codex plugin marketplace remove "${MARKETPLACE_NAME}" 2>&1)"; then
  printf '%s\n' "${REMOVE_OUTPUT}"
else
  REMOVE_STATUS=$?
  if [[ "${REMOVE_STATUS}" -ne 1 || "${REMOVE_OUTPUT}" != "Error: marketplace \`${MARKETPLACE_NAME}\` is not configured or installed" ]]; then
    printf '%s\n' "${REMOVE_OUTPUT}" >&2
    exit "${REMOVE_STATUS}"
  fi
fi
codex plugin marketplace add "${REPO_ROOT}"
codex plugin remove "${PLUGIN_SELECTOR}"
codex plugin add "${PLUGIN_SELECTOR}"
python3 -B - "${CODEX_HOME_DIR}" "${MARKETPLACE_NAME}" "${PLUGIN_SELECTOR%%@*}" "${REPO_ROOT}" <<'PY'
import json
from pathlib import Path
import sys
home, marketplace, plugin, source = sys.argv[1:]
source = Path(source) / 'plugins/codex-dsh-partner'
version = json.loads((source / '.codex-plugin/plugin.json').read_text())['version']
cache = Path(home) / 'plugins/cache' / marketplace / plugin / version
expected = {p.relative_to(source): p.read_bytes() for p in source.rglob('*') if p.is_file()}
actual = {p.relative_to(cache): p.read_bytes() for p in cache.rglob('*') if p.is_file()}
if actual != expected or any(p.is_symlink() for p in cache.rglob('*')):
    sys.exit('ERROR: installed cache differs from the portable source package')
print('[codex-dsh-partner] Verified clean skill-only cache version ' + version)
PY
printf '%s\n' '[codex-dsh-partner] Reinstall complete. Start a new Codex session to load the updated skill.'
