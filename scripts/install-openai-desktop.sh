#!/usr/bin/env bash
# Official Arch bootstrap preserves OpenAI's pinned key and release verification.
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
source "$ROOT/scripts/package-policy.sh"
if [[ "${1:-}" == --dry-run ]]; then
    printf 'Would install the official ChatGPT/Codex GUI from the signed OpenAI Arch repository.\n'
    exit 0
fi
[[ $# == 0 ]] || exit 2
if server=$(pacman-conf --repo openai-chatgpt Server 2>/dev/null); then
    [[ "$server" == https://persistent.oaistatic.com/codex-app-prod/linux/arch/* ]] || {
        printf 'Existing OpenAI repository has an unexpected server; preserved.\n' >&2; exit 1;
    }
    signature=$(pacman-conf --repo openai-chatgpt SigLevel)
    for required in PackageRequired PackageTrustedOnly DatabaseRequired DatabaseTrustedOnly; do
        [[ "$signature" == *"$required"* ]] || { printf 'OpenAI repository signature policy is insufficient.\n' >&2; exit 1; }
    done
    installed=$(pacman -Q chatgpt-bin 2>/dev/null | cut -d' ' -f2) || installed=''
    available=$(LC_ALL=C pacman -Si chatgpt-bin | awk '/^Version[[:space:]]*:/ {print $3}')
    if [[ -n "$installed" && "$installed" == "$available" ]]; then
        printf 'Official ChatGPT/Codex GUI already matches the configured repository.\n'
        exit 0
    fi
    exec sudo pacman -Syu --needed "${PACMAN_FLAGS[@]}" chatgpt-bin
fi
umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
curl --proto '=https' --tlsv1.2 --connect-timeout 15 --max-time 120 -fL \
    https://persistent.oaistatic.com/codex-app-prod/linux/install-arch.sh -o "$work/install-arch.sh"
# Preserve upstream's verification. Only pre-answer the reviewed transaction.
# Fail closed if that invocation changes, rather than blindly editing it.
python3 - "$work/install-arch.sh" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text()
old = 'pacman --config "$temporary/pacman.conf" -Syu --needed "$package_name-bin"'
if text.count(old) != 1:
    raise SystemExit('Official desktop bootstrap changed; review its transaction before running it.')
path.write_text(text.replace(old, old + ' --noconfirm --ask=4'))
PY
sudo bash "$work/install-arch.sh"
