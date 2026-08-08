#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

usage() {
    cat <<'EOF'
Usage:
  scripts/compose-build.sh --release RELEASE --board BOARD --product PRODUCT [options]

Releases:
  kirkstone-humble | scarthgap-jazzy

Boards:
  qemuarm64 | jetson-agx-orin | jetson-orin-nano | raspberrypi4 |
  raspberrypi5 | rb3-gen2

Products:
  base | l2-data | l4-autonomy | embodied

Options:
  --feature containers       Add OCI runtime
  --feature ota              Add RAUC client layer
  --feature development      Add engineering tools
  --run                      Execute kas build after validation
EOF
}

release=""
board=""
product=""
run_build=0
features=()

while (($#)); do
    case "$1" in
        --release)
            release="${2:-}"
            shift 2
            ;;
        --board)
            board="${2:-}"
            shift 2
            ;;
        --product)
            product="${2:-}"
            shift 2
            ;;
        --feature)
            features+=("${2:-}")
            shift 2
            ;;
        --run)
            run_build=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Unknown argument: $1" >&2
            usage >&2
            exit 2
            ;;
    esac
done

case "$release" in
    kirkstone-humble|scarthgap-jazzy) ;;
    *) echo "Unsupported release: $release" >&2; exit 2 ;;
esac

case "$product" in
    base|l2-data|l4-autonomy|embodied) ;;
    *) echo "Unsupported product: $product" >&2; exit 2 ;;
esac

configs=("kas/base.yml" "kas/releases/${release}.yml")

case "$board" in
    qemuarm64)
        configs+=("kas/machines/qemuarm64.yml")
        ;;
    jetson-agx-orin|jetson-orin-nano)
        if [[ "$release" == "kirkstone-humble" ]]; then
            configs+=("kas/bsp/tegra-kirkstone.yml")
        else
            configs+=("kas/bsp/tegra-scarthgap.yml")
        fi
        configs+=("kas/machines/${board}.yml")
        ;;
    raspberrypi4)
        if [[ "$release" == "kirkstone-humble" ]]; then
            configs+=("kas/bsp/raspberrypi-kirkstone.yml")
        else
            configs+=("kas/bsp/raspberrypi-scarthgap.yml")
        fi
        configs+=("kas/machines/raspberrypi4.yml")
        ;;
    raspberrypi5)
        if [[ "$release" != "scarthgap-jazzy" ]]; then
            echo "raspberrypi5 is supported only by the scarthgap-jazzy baseline." >&2
            exit 2
        fi
        configs+=("kas/bsp/raspberrypi-scarthgap.yml" "kas/machines/raspberrypi5.yml")
        ;;
    rb3-gen2)
        cat <<EOF
RB3 Gen 2 uses the Qualcomm Linux vendor-workspace build path.

Requested profile:
  release: $release
  product: $product

Initialize the matching Qualcomm Linux release manifest, then add:
  meta-my-autodrive
  the matching meta-ros layers

Use config/build-matrix.yaml and docs/multi-platform-build-architecture.md
for the required layer and product policy. Generic kas execution is intentionally
blocked because the Qualcomm BSP is distributed as a coordinated vendor release.
EOF
        exit 0
        ;;
    *)
        echo "Unsupported board: $board" >&2
        exit 2
        ;;
esac

configs+=("kas/products/${product}.yml")

for feature in "${features[@]}"; do
    case "$feature" in
        development|wsl2)
            configs+=("kas/features/${feature}.yml")
            ;;
        containers|ota)
            if [[ "$release" == "kirkstone-humble" ]]; then
                configs+=("kas/features/${feature}-kirkstone.yml")
            else
                configs+=("kas/features/${feature}-scarthgap.yml")
            fi
            ;;
        *)
            echo "Unsupported feature: $feature" >&2
            exit 2
            ;;
    esac
done

kas_config="$(IFS=:; echo "${configs[*]}")"
build_dir="build/${release}/${board}/${product}"

echo "Validated build composition:"
echo "  release: $release"
echo "  board:   $board"
echo "  product: $product"
echo "  build:   $build_dir"
echo "  kas:     $kas_config"

if ((run_build)); then
    # shellcheck disable=SC1091
    source "$repo_root/config/resource-budget.env"

    oversized_build=0
    if [[ "$release" != "scarthgap-jazzy" || "$board" != "qemuarm64" || "$product" != "base" ]]; then
        oversized_build=1
    fi
    for feature in "${features[@]}"; do
        if [[ "$feature" != "wsl2" ]]; then
            oversized_build=1
        fi
    done

    if ((MY_AUTODRIVE_DISK_BUDGET_GB <= 40 && oversized_build)); then
        if [[ "${MY_AUTODRIVE_ALLOW_OVERSIZE_BUILD:-NO}" != "YES" ]]; then
            cat >&2 <<'EOF'
Build blocked by the 40 GiB safety policy.

Only the Scarthgap/Jazzy qemuarm64 base image, optionally with the wsl2
feature, is allowed locally. ROS 2, containers, OTA, hardware BSP and
multi-release builds are not guaranteed to stay within 40 GiB.

Use an external disk or remote builder for larger targets. The override
MY_AUTODRIVE_ALLOW_OVERSIZE_BUILD=YES exists for a future environment with
independently verified storage, not for the current Windows system disk.
EOF
            exit 3
        fi
    fi

    "$repo_root/scripts/lib/resource-guard.sh" --check-start

    if [[ -x "$repo_root/.venv/bin/kas" ]]; then
        kas_bin="$repo_root/.venv/bin/kas"
    elif command -v kas >/dev/null 2>&1; then
        kas_bin="$(command -v kas)"
    else
        echo "kas is not installed or not available in PATH." >&2
        exit 127
    fi

    setsid env KAS_BUILD_DIR="$build_dir" "$kas_bin" build "$kas_config" &
    build_pid=$!
    "$repo_root/scripts/lib/resource-guard.sh" --monitor-pid "$build_pid" &
    monitor_pid=$!

    set +e
    wait "$build_pid"
    build_status=$?
    kill "$monitor_pid" >/dev/null 2>&1
    wait "$monitor_pid" >/dev/null 2>&1
    set -e

    exit "$build_status"
fi
