#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck disable=SC1091
source "$repo_root/config/resource-budget.env"

usage_bytes() {
    du -sx -B1 "$repo_root" 2>/dev/null | awk '{print $1}'
}

bytes_to_gib() {
    awk -v bytes="$1" 'BEGIN {printf "%.2f", bytes / 1024 / 1024 / 1024}'
}

budget_bytes=$((MY_AUTODRIVE_DISK_BUDGET_GB * 1024 * 1024 * 1024))
warn_bytes=$((MY_AUTODRIVE_DISK_WARN_GB * 1024 * 1024 * 1024))
stop_bytes=$((MY_AUTODRIVE_DISK_STOP_GB * 1024 * 1024 * 1024))

windows_free_gib() {
    local powershell_path=""
    if command -v powershell.exe >/dev/null 2>&1; then
        powershell_path="$(command -v powershell.exe)"
    elif [[ -x /mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe ]]; then
        powershell_path=/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe
    else
        return 1
    fi

    "$powershell_path" -NoProfile -Command \
        '[math]::Floor((Get-PSDrive -Name C).Free / 1GB)' 2>/dev/null | tr -d '\r' | tail -1
}

report() {
    local current_bytes remaining_bytes virtual_free windows_free
    current_bytes="$(usage_bytes)"
    remaining_bytes=$((budget_bytes - current_bytes))
    if ((remaining_bytes < 0)); then
        remaining_bytes=0
    fi
    virtual_free="$(df -Pk "$repo_root" | awk 'NR==2 {printf "%.0f", $4 / 1024 / 1024}')"

    printf '%s\n' 'my-meta-ros storage budget'
    printf '  hard project budget: %s GiB\n' "$MY_AUTODRIVE_DISK_BUDGET_GB"
    printf '  warning threshold:   %s GiB\n' "$MY_AUTODRIVE_DISK_WARN_GB"
    printf '  automatic stop:      %s GiB\n' "$MY_AUTODRIVE_DISK_STOP_GB"
    printf '  current repo usage:  %s GiB\n' "$(bytes_to_gib "$current_bytes")"
    printf '  remaining budget:    %s GiB\n' "$(bytes_to_gib "$remaining_bytes")"
    printf '  WSL virtual free:    %s GiB (not trusted as Windows physical free space)\n' "$virtual_free"

    if windows_free="$(windows_free_gib)" && [[ "$windows_free" =~ ^[0-9]+$ ]]; then
        printf '  Windows C: free:     %s GiB\n' "$windows_free"
    else
        printf '%s\n' '  Windows C: free:     unavailable; user-declared 40 GiB budget remains authoritative'
    fi
}

check_start() {
    local current_bytes
    current_bytes="$(usage_bytes)"
    report

    if ((current_bytes >= stop_bytes)); then
        printf 'ERROR: workspace already reached the %s GiB stop threshold.\n' \
            "$MY_AUTODRIVE_DISK_STOP_GB" >&2
        return 1
    fi

    if ((current_bytes >= warn_bytes)); then
        printf 'ERROR: workspace is above the %s GiB warning threshold; clean generated data before building.\n' \
            "$MY_AUTODRIVE_DISK_WARN_GB" >&2
        return 1
    fi
}

monitor_pid() {
    local target_pid="$1" current_bytes current_gib

    while kill -0 "$target_pid" >/dev/null 2>&1; do
        sleep "$MY_AUTODRIVE_MONITOR_INTERVAL_SECONDS"
        current_bytes="$(usage_bytes)"
        current_gib="$(bytes_to_gib "$current_bytes")"

        if ((current_bytes >= stop_bytes)); then
            printf '\nERROR: workspace reached %s GiB; stopping the build to protect the Windows disk.\n' \
                "$current_gib" >&2
            kill -TERM -- "-$target_pid" 2>/dev/null || kill -TERM "$target_pid" 2>/dev/null || true
            sleep 5
            kill -KILL -- "-$target_pid" 2>/dev/null || kill -KILL "$target_pid" 2>/dev/null || true
            return 90
        fi

        if ((current_bytes >= warn_bytes)); then
            printf 'WARN: workspace usage is %s GiB; automatic stop is %s GiB.\n' \
                "$current_gib" "$MY_AUTODRIVE_DISK_STOP_GB" >&2
        fi
    done
}

case "${1:---report}" in
    --report)
        report
        ;;
    --check-start)
        check_start
        ;;
    --monitor-pid)
        [[ $# -eq 2 ]] || { echo 'Usage: resource-guard.sh --monitor-pid PID' >&2; exit 2; }
        monitor_pid "$2"
        ;;
    *)
        echo 'Usage: resource-guard.sh [--report|--check-start|--monitor-pid PID]' >&2
        exit 2
        ;;
esac
