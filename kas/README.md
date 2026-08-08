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
- L4 算法包通过 `MY_AUTODRIVE_L4_ROS_PACKAGES` 后续按产品白名单加入。
- EMOS/EmbodiedAgents 计划以 OCI image 交付，不直接加入基础 rootfs。
- RB3 Gen 2 使用 Qualcomm Linux vendor workspace，再复用产品层和接口。
