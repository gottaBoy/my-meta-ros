#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mode="${1:---report}"
confirmation="${2:-}"

report_path() {
    local path="$1"
    if [[ -e "$path" ]]; then
        du -sh "$path"
    else
        printf '0\t%s (not present)\n' "$path"
    fi
}

report() {
    printf '%s\n' 'Generated workspace usage:'
    report_path "$repo_root/build"
    report_path "$repo_root/downloads"
    report_path "$repo_root/sstate-cache"
    report_path "$repo_root/.venv"
    "$repo_root/scripts/lib/resource-guard.sh" --report
    cat <<'EOF2'

Deleting Linux files frees space inside ext4, but a sparse WSL VHDX might not
return that space to Windows immediately. This script never compacts, resizes,
or modifies the WSL VHDX.
EOF2
}

case "$mode" in
    --report)
        report
        ;;
    --remove-builds)
        [[ "$confirmation" == "DELETE_BUILDS_ONLY" ]] || {
            echo 'Blocked. Use --remove-builds DELETE_BUILDS_ONLY.' >&2
            exit 2
        }
        rm -rf -- "$repo_root/build"
        report
        ;;
    --remove-caches)
        [[ "$confirmation" == "DELETE_DOWNLOADS_AND_SSTATE" ]] || {
            echo 'Blocked. Use --remove-caches DELETE_DOWNLOADS_AND_SSTATE.' >&2
            exit 2
        }
        rm -rf -- "$repo_root/downloads" "$repo_root/sstate-cache"
        report
        ;;
    *)
        echo 'Usage: cleanup-generated.sh [--report|--remove-builds DELETE_BUILDS_ONLY|--remove-caches DELETE_DOWNLOADS_AND_SSTATE]' >&2
        exit 2
        ;;
esac
