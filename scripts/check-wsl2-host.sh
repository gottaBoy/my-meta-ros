#!/usr/bin/env bash
set -u

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck disable=SC1091
source "$repo_root/config/resource-budget.env"

pass_count=0
warn_count=0
fail_count=0

pass() {
    printf 'PASS  %s\n' "$1"
    pass_count=$((pass_count + 1))
}

warn() {
    printf 'WARN  %s\n' "$1"
    warn_count=$((warn_count + 1))
}

fail() {
    printf 'FAIL  %s\n' "$1"
    fail_count=$((fail_count + 1))
}

printf '%s\n' 'my-meta-ros WSL2/Yocto host check'
printf 'Repository: %s\n\n' "$repo_root"

if grep -qi microsoft /proc/sys/kernel/osrelease 2>/dev/null; then
    pass "WSL2 kernel detected"
else
    warn "WSL2 kernel not detected; checks continue for a generic Linux host"
fi

filesystem_type="$(findmnt -T "$repo_root" -n -o FSTYPE 2>/dev/null || true)"
case "$filesystem_type" in
    ext4|xfs|btrfs)
        pass "Repository is on Linux filesystem: $filesystem_type"
        ;;
    9p|drvfs|fuseblk)
        fail "Repository is on Windows-mounted filesystem: $filesystem_type; move it under the WSL Linux filesystem"
        ;;
    *)
        warn "Repository filesystem could not be classified: ${filesystem_type:-unknown}"
        ;;
esac

cpu_count="$(nproc)"
if ((cpu_count >= 8)); then
    pass "CPU capacity: ${cpu_count} logical CPUs"
else
    warn "CPU capacity is low for Yocto builds: ${cpu_count} logical CPUs"
fi

memory_gib="$(awk '/MemTotal/ {printf "%d", $2 / 1024 / 1024}' /proc/meminfo)"
if ((memory_gib >= 14)); then
    pass "Memory capacity: approximately ${memory_gib} GiB"
elif ((memory_gib >= 8)); then
    warn "Memory is usable but parallelism should be limited: approximately ${memory_gib} GiB"
else
    fail "At least 8 GiB memory is required for the planned build"
fi

pass "Project disk use is capped at ${MY_AUTODRIVE_DISK_BUDGET_GB} GiB by config/resource-budget.env"
"$repo_root/scripts/lib/resource-guard.sh" --report

required_commands=(
    awk bzip2 chrpath cpio diffstat file g++ gawk gcc git gzip lz4 make
    patch perl python3 rsync sed socat tar texi2any unzip wget xz zstd
)

missing_commands=()
for command_name in "${required_commands[@]}"; do
    if ! command -v "$command_name" >/dev/null 2>&1; then
        missing_commands+=("$command_name")
    fi
done

if ((${#missing_commands[@]} == 0)); then
    pass "Yocto host command set is installed"
else
    fail "Missing Yocto host commands: ${missing_commands[*]}"
fi

if [[ -x "$repo_root/.venv/bin/kas" ]]; then
    pass "Repository-local kas found: $($repo_root/.venv/bin/kas --version 2>/dev/null | head -1)"
elif command -v kas >/dev/null 2>&1; then
    pass "System kas found: $(kas --version 2>/dev/null | head -1)"
else
    fail "kas is not installed; review scripts/bootstrap-wsl2.sh --plan"
fi

if [[ -e /dev/kvm ]]; then
    pass "/dev/kvm is available for accelerated QEMU"
else
    warn "/dev/kvm is unavailable; QEMU will use slower TCG emulation"
fi

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    pass "Docker is usable inside WSL2"
else
    warn "Docker is optional for D0/D1 and will not be installed automatically"
fi

printf '\nSummary: %d pass, %d warning, %d failure\n' "$pass_count" "$warn_count" "$fail_count"

if ((fail_count > 0)); then
    exit 1
fi
