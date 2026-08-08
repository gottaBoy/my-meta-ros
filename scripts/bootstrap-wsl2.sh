#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mode="${1:---plan}"
confirmation="${2:-}"

packages=(
    build-essential chrpath cpio debianutils diffstat file gawk gcc git
    iputils-ping libacl1 libegl1-mesa liblz4-tool locales mesa-common-dev
    python3 python3-git python3-jinja2 python3-pexpect python3-pip python3-yaml
    python3-subunit python3-venv rsync socat texinfo unzip wget xz-utils zstd
)

print_plan() {
    cat <<EOF2
Safe WSL2 bootstrap plan

This installs only standard Yocto build-host packages and a repository-local
Python virtual environment containing kas 5.4. It does not install Docker,
modify Windows settings, resize WSL, or start a Yocto build.

Project hard disk budget: 40 GiB

Preview Ubuntu package changes:

  ./scripts/bootstrap-wsl2.sh --simulate

Explicit installation command:

  ./scripts/bootstrap-wsl2.sh --install I_REVIEWED_APT_SIMULATION

After installation:

  ./scripts/check-wsl2-host.sh
  ./scripts/compose-build.sh \\
    --release scarthgap-jazzy \\
    --board qemuarm64 \\
    --product base \\
    --feature wsl2
EOF2
}

case "$mode" in
    --plan|--print|-h|--help)
        print_plan
        ;;
    --simulate)
        "$repo_root/scripts/lib/resource-guard.sh" --report
        apt-get -s install "${packages[@]}"
        ;;
    --install)
        if [[ "$confirmation" != "I_REVIEWED_APT_SIMULATION" ]]; then
            echo 'Installation blocked: explicit confirmation token is required.' >&2
            print_plan >&2
            exit 2
        fi
        "$repo_root/scripts/lib/resource-guard.sh" --check-start
        sudo apt-get -s install "${packages[@]}"
        printf '%s\n' 'The apt simulation above completed. Starting the explicitly confirmed installation.'
        sudo apt-get update
        sudo apt-get install -y --no-install-recommends "${packages[@]}"
        sudo locale-gen en_US.UTF-8
        python3 -m venv "$repo_root/.venv"
        "$repo_root/.venv/bin/python" -m pip install --upgrade pip
        "$repo_root/.venv/bin/python" -m pip install 'kas==5.4'
        sudo apt-get clean
        "$repo_root/scripts/check-wsl2-host.sh"
        ;;
    *)
        echo "Unsupported option: $mode" >&2
        echo "Use --plan, --simulate, or --install I_REVIEWED_APT_SIMULATION." >&2
        exit 2
        ;;
esac
