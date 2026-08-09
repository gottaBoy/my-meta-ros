# KAS build composition

构建配置按以下顺序组合：

```text
kas/base.yml
:kas/releases/<release>.yml
:kas/bsp/<optional-bsp-release>.yml
:kas/machines/<machine>.yml
:kas/products/<product>.yml
:kas/features/<optional-feature>.yml
```

推荐使用 `scripts/compose-build.sh`，由脚本选择 BSP 分支并阻止已知非法组合。

示例：

```bash
./scripts/compose-build.sh --release scarthgap-jazzy --board qemuarm64 --product base
./scripts/compose-build.sh --release scarthgap-jazzy --board jetson-agx-orin --product l4-autonomy --feature containers
./scripts/compose-build.sh --release kirkstone-humble --board raspberrypi4 --product l2-data
```

当前限制：

- 配置使用 release branch，量产前必须固定 commit。
- `meta-virtualization` 只在启用 `containers` feature 时加入，并严格使用与 Yocto 相同的 LTS 分支。
- Kirkstone/Scarthgap 的容器包名为 `containerd-opencontainers` 和 `runc-opencontainers`；不要照搬 master 分支包名。
- Kirkstone/Scarthgap 要求 `meta-oe`、`meta-python`、`meta-networking` 和 `meta-filesystems`；`meta-selinux` 是推荐但非必需依赖。
- `ota` 只加入 RAUC 客户端基础，尚未定义各 BSP 的 slot 和 bundle。
- 当前 L2 数采和 L4 智驾服务都依赖 Docker 启动，而 `containers` feature 目前只加入 containerd/runc；它不保证现有 Docker CLI、Docker API、Compose 或 Docker socket 启动流程可直接运行。
- 第一个 L2/L4 Yocto 实机版本需先选择 Docker/Moby 兼容实现；长期通过 OCI Runtime Adapter 再评估迁移 Kanto/containerd。
- 当前 `l2-data` 和 `l4-autonomy` product 不会自动加入 `containers` 或 `ota`。在受控 deployment profile 完成前，OTA 构建必须显式组合 `--feature containers --feature ota`，并且只能在远程 Builder/外置盘执行。
- L4 算法包通过 `MY_AUTODRIVE_L4_ROS_PACKAGES` 后续按产品白名单加入。
- EMOS/EmbodiedAgents 计划以 OCI image 交付，不直接加入基础 rootfs。
- RB3 Gen 2 使用 Qualcomm Linux vendor workspace，再复用产品层和接口。
