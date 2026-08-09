# my-meta-ros

面向智驾与具身智能设备的 Yocto/OpenEmbedded + ROS 2 系统集成项目。

目标是构建一条从 BSP、嵌入式 Linux、ROS 2 中间件，到 SDV 运维能力和上层具身智能的完整链路：

```mermaid
flowchart TD
    A[车端硬件与 BSP<br/>Jetson Orin / x86_64 / ARM64] --> B[Yocto / OpenEmbedded<br/>可复现嵌入式 Linux]
    B --> C[meta-ros<br/>ROS 2 Jazzy]
    B --> D[SDV 基础设施<br/>Kanto / containerd / RAUC / KUKSA]
    C --> E[确定性机器人能力<br/>Autoware / Nav2 / ros2_control / Kompass]
    D --> F[应用部署、OTA、遥测与远程运维]
    E --> G[EMOS / EmbodiedAgents<br/>语义理解、记忆、任务编排]
    F --> G
    G --> H[Web UI / 运维台 / 人机交互]
    G --> I[受约束的 ROS 2 Action/Service]
    I --> E
```

> 上层智能只生成任务和调用受约束的技能，不直接向转向、制动、电机等执行器下发原始控制量。

## 文档

- [智驾、数采与具身智能平台主蓝图](docs/architecture-master-blueprint.md)
- [SDV 平台 C4 软件架构](docs/c4-software-architecture.md)
- [AI 原生 SDV 功能模块与 AUTOSAR 能力映射](docs/autosar-module-benchmark.md)
- [hawkBit 汽车 OTA 适用性与当前 Fork 审计](docs/ota-hawkbit-assessment.md)
- [aura-ota-agent 车端 OTA 差距分析](docs/aura-ota-agent-gap-analysis.md)
- [aura-ota-agent、zota-cli 与 mcu-updater 联合分析](docs/vehicle-ota-service-integration-analysis.md)
- [ZEOL 与 zota-cli/aura-ota-agent 电检职责边界](docs/zeol-zota-eol-boundary.md)
- [RAUC/UCM 车端 OTA 架构与实施方案](docs/rauc-ucm-ota-architecture.md)
- [L2/L4 OTA 分阶段实施计划](docs/ota-staged-implementation-plan.md)
- [中国量产合规与行业标准工具链方案](docs/china-compliance-toolchain.md)
- [开源项目选型、架构与实施路线](docs/opensource-project-landscape.md)
- [L2 数采、L4 智驾与具身智能多平台构建架构](docs/multi-platform-build-architecture.md)
- [全局差距分析与行业方案对标](docs/gap-analysis-and-benchmark.md)
- [KAS 配置组合说明](kas/README.md)

## 推荐基线

- **存量维护**：Yocto Kirkstone 4.0 LTS + ROS 2 Humble；Kirkstone 上游支持已于 2026 年 4 月结束，只用于已冻结产品和供应商 BSP。
- **当前主线**：Yocto Scarthgap 5.0 LTS + ROS 2 Jazzy + `meta-ros`，用于新产品和新功能。
- **新项目评估**：Yocto Wrynose 6.0 LTS + ROS 2 Jazzy；是否采用取决于目标 BSP 和供应商驱动的成熟度。
- **Jetson BSP**：使用 OE4T `meta-tegra`，必须锁定与 JetPack/L4T、Yocto 分支相匹配的组合。
- **ROS 2 基础能力**：Cyclone DDS/Fast DDS、`ros2_control`、诊断、日志、生命周期管理。
- **智驾优先项目**：Autoware；小车和低速机器人优先 Nav2/Kompass。
- **具身智能层**：EMOS/EmbodiedAgents 运行于非安全关键域，通过白名单 ROS 2 接口调用底层技能。
- **量产部署**：ROS 2 核心原生编入镜像；EMOS、VLM、Web UI 等高变更应用优先使用 OCI 容器。

## 当前阶段

仓库已经提供两套 Yocto/ROS 版本、Jetson/Raspberry Pi BSP 组合、四类产品镜像和功能 overlays 的初始骨架。

先校验一个构建组合：

```bash
./scripts/compose-build.sh \
  --release scarthgap-jazzy \
  --board qemuarm64 \
  --product l2-data
```

配置矩阵位于 `config/build-matrix.yaml`。下一步应先完成 QEMU ARM64 的实际构建，再按 Raspberry Pi、Jetson、Qualcomm 的顺序验证 BSP。

WSL2 主机准备：

```bash
./scripts/check-wsl2-host.sh
./scripts/bootstrap-wsl2.sh --print
./scripts/bootstrap-wsl2.sh --simulate
./scripts/check-compliance.py
./scripts/check-sdv-capabilities.py
./scripts/check-autosar-mapping.py
```

> WSL2 的 `df` 显示的是虚拟 ext4 上限，不代表 Windows 物理盘空间。本项目当前执行 40 GiB 硬预算，超过 30 GiB 禁止启动新构建，达到 38 GiB 自动终止构建。
