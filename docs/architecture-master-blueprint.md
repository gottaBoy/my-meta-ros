# 智驾、数采与具身智能平台主蓝图

版本：0.1

日期：2026-08-08

## 1. 蓝图目标

本蓝图定义项目未来持续“拼图式”演进的统一边界，避免 Yocto、ROS 2、Autoware、AUTOSAR、SDV、容器、OTA 和具身智能各自形成孤岛。

平台同时服务三类产品：

- **L2 数据平台**：传感器接入、统一时间、可靠录制、数据质量、上传和远程诊断。
- **L4 智驾平台**：感知、定位、预测、规划、控制、车辆接口、安全监管和最小风险状态。
- **具身智能平台**：自然语言、多模态理解、任务编排、记忆和人机交互，通过受约束技能调用 L4/机器人能力。

支持的基础组合：

- Yocto Kirkstone + ROS 2 Humble：存量维护线。
- Yocto Scarthgap + ROS 2 Jazzy：当前开发主线。
- NVIDIA Jetson AGX Orin、Orin Nano。
- Raspberry Pi 4、Raspberry Pi 5。
- Qualcomm RB3 Gen 2。
- QEMU ARM64：开发和 CI 的第一个目标平台。

## 2. 核心架构判断

### 2.1 不把 ROS 2 等同于 AUTOSAR

ROS 2、DDS、systemd 和容器可以覆盖部分 AUTOSAR Adaptive Platform 的工程能力，但这不代表实现了 AUTOSAR 标准，也不代表获得 AUTOSAR 合规或功能安全认证。

本项目采用三层策略：

1. **能力对齐**：对齐执行、状态、通信、健康、诊断、更新、持久化、安全和时间同步等能力。
2. **接口预留**：预留 SOME/IP、VSS、UDS/DoIP、SOVD 和商业 AUTOSAR Adaptive 栈适配点。
3. **合规隔离**：需要 AUTOSAR 合规的项目，可替换对应平台服务，而不重写 L2/L4/具身应用接口。

### 2.2 采用“安全岛 + 高性能域控”

量产 L4 平台不应让 Linux/ROS 2 节点直接承担全部车辆安全责任。

推荐拓扑：

- **安全 MCU/车辆控制器**：AUTOSAR Classic、RTOS 或经过安全认证的专用软件，承担执行器闭环、E2E、看门狗、故障安全和最终仲裁。
- **高性能域控 HPC**：Yocto Linux + ROS 2 + Autoware/自研算法，承担计算密集型感知、定位、规划和非最终安全控制。
- **应用/智能域**：容器化 EMOS、VLM/LLM、Web UI、云连接和运营逻辑。

PoC 阶段可以软件模拟安全 MCU，但接口和故障边界必须从第一天保留。

### 2.3 原生确定性域与容器应用域分离

原生部署：

- BSP、驱动、时间同步。
- CAN/以太网车辆网关。
- Safety Supervisor、Mode Manager、Command Arbiter。
- 确定性 ROS 2 技能和必要的实时节点。

容器部署：

- EMOS/EmbodiedAgents。
- Web UI、云连接、数据上传。
- VLM/LLM、模型适配器。
- 快速变化且非安全关键的应用。

## 3. 行业架构对标

```mermaid
flowchart LR
    Classic[AUTOSAR Classic<br/>MCU / BSW / RTE / Diagnostics] --> Safety[安全岛与车辆最终控制]
    Adaptive[AUTOSAR Adaptive<br/>Execution / State / Communication / UCM / PHM] --> Platform[高性能域控平台服务]
    Score[Eclipse S-CORE<br/>开源安全车载核心] --> Platform
    Leda[Leda / Kanto / KUKSA<br/>SDV 运维与车辆数据] --> SDV[应用生命周期 / VSS / OTA]
    EWAOL[EWAOL / SOAFEE<br/>容器与虚拟化] --> Runtime[混合工作负载运行环境]
    AGL[AGL<br/>Yocto 产品化 / HMI / QA] --> Product[产品层与硬件认证]
    Autoware[Autoware<br/>ROS 2 L4 功能栈] --> AD[L4 感知规划控制]
    EMOS[EMOS / EmbodiedAgents] --> Agent[具身智能与任务编排]

    Safety --> Target[本项目目标平台]
    Platform --> Target
    SDV --> Target
    Runtime --> Target
    Product --> Target
    AD --> Target
    Agent --> Target
```

对标不是复制某个完整发行版，而是分别吸收其强项：

| 参考体系 | 主要吸收能力 | 不直接照搬的原因 |
|---|---|---|
| AUTOSAR Classic | CAN/诊断/E2E/看门狗/车辆状态机/安全 MCU 边界 | Linux HPC 不能替代 Classic 安全 ECU |
| AUTOSAR Adaptive | 服务化、执行管理、状态管理、PHM、UCM、IAM、诊断 | 完整合规实现通常依赖商业栈和项目认证 |
| Eclipse S-CORE | 开源安全车载核心、现代 C++、可验证平台服务 | 生态仍在快速演进，需要按组件成熟度采用 |
| Eclipse Leda | Kanto、KUKSA、OTA、遥测的一体化思路 | 发行基线和维护状态不适合作为新产品直接底座 |
| EWAOL/SOAFEE | 容器、虚拟化、VirtIO、云原生工作负载 | 公开参考基线主要面向较老 Yocto 组合 |
| Open AD Kit | Yocto 基础系统与容器化 Autoware 解耦 | 需重做 Scarthgap/Jazzy 和目标 BSP 适配 |
| AGL | feature/profile、distro、HMI、QA 和多 BSP 产品化 | 不提供完整 L4 智驾功能栈 |
| Autoware | L4 功能分层、车辆接口、诊断、MRM、仿真测试 | 通常不负责底层 Yocto/OTA/设备管理 |
| EMOS | agent、工具调用、任务编排、自动 UI | 不能进入安全关键控制闭环 |

## 4. AUTOSAR 能力映射

本节把 AUTOSAR 作为车端车规平台的能力基线，而不是要求项目照抄其软件结构。完整的 37 模块逐项映射、主要功能、差距和替换策略见 `docs/autosar-module-benchmark.md`，机器可读关系见 `config/autosar-module-mapping.yaml`。

对标关系分为五类：平台能力近似、需要协议/语义 Adapter、Adaptive 上层应用、Classic 安全岛能力、AUTOSAR 车端范围外扩展。Autoware、L2 Recorder、模型运行时、EMOS 和云端数据闭环属于项目面向 AI 时代增加的能力，不应伪装成 AUTOSAR Functional Cluster。

### 4.1 Adaptive Platform 对标

| AUTOSAR Adaptive 能力 | 本项目对应组件 | 首选技术 | 阶段 |
|---|---|---|---|
| Execution Management | `execution-manager` | systemd + 容器应用管理 | P0-P2 |
| State Management | `mode-manager` | ROS 2 lifecycle + 显式平台状态机 | P1-P3 |
| Communication Management | `communication-gateway` | ROS 2/DDS，预留 SOME/IP | P1-P3 |
| Update and Configuration Management | `update-manager` | RAUC + 应用管理 + Uptane/TUF 等价元数据 | P2 |
| Platform Health Management | `platform-health-manager` | watchdog + deadline/heartbeat + diagnostics | P1-P3 |
| Diagnostics | `diagnostic-manager` | ROS diagnostics + UDS/DoIP + SOVD 适配 | P1-P3 |
| Persistency | `persistency-service` | 版本化 KV/SQLite + schema migration | P1-P2 |
| Log and Trace | `observability-agent` | journald + LTTng/ros2_tracing + OpenTelemetry | P1-P2 |
| Time Synchronization | `time-sync-manager` | PTP/gPTP + GNSS PPS + chrony/phc2sys | P1 |
| Identity and Access Management | `identity-policy-manager` | TPM/HSM + SROS2/DDS Security + RBAC | P2 |
| Cryptography | `crypto-service` | kernel crypto + TPM/HSM + OpenSSL provider | P2 |
| Network Management | `network-manager` | systemd-networkd/NetworkManager + VLAN/TSN policy | P1-P2 |

### 4.2 Classic Platform 对标

| AUTOSAR Classic 能力 | 本项目对应边界 | 说明 |
|---|---|---|
| MCAL/ECU Abstraction | BSP、kernel driver、vendor HAL | 只做能力映射，不宣称 MCAL 合规 |
| RTE/SWC | ROS 2 node/component + interface package | ROS graph 不等于 AUTOSAR RTE |
| COM/PduR/CanIf | SocketCAN、SOME/IP gateway、vehicle gateway | 协议路由集中在车辆网关 |
| DCM/DEM | diagnostic manager、DTC store | 后续接 UDS/DoIP/SOVD |
| NvM | persistency service | 需要版本、事务、恢复和磨损策略 |
| WdgM | hardware watchdog + safety supervisor | 最终看门狗优先位于安全 MCU |
| E2E Protection | counter/CRC/data ID + deadline checks | DDS QoS 不能替代应用 E2E 保护 |
| OS/SchM | RTOS 或 Linux PREEMPT_RT/systemd | 安全 MCU 与 HPC 分别实现 |
| XCP/标定 | calibration gateway | 与生产诊断和权限隔离 |

### 4.3 与 AUTOSAR 的集成点

```mermaid
flowchart LR
    MCU[AUTOSAR Classic MCU] <-->|CAN / Ethernet<br/>E2E protected frames| VG[Vehicle Gateway]
    AP[Commercial AUTOSAR Adaptive<br/>or S-CORE services] <-->|SOME/IP / DDS Adapter| CG[Communication Gateway]
    VG --> ROS[ROS 2 Vehicle Interface]
    CG --> ROS
    ROS --> AD[Autoware / L4 Stack]
    ROS --> DATA[L2 Recorder / Diagnostics]
    AGENT[EMOS Agent Gateway] -->|Whitelisted Actions| ROS
```

关键原则：

- `vehicle-gateway` 是 Linux 域访问线控和车辆信号的唯一入口。
- SOME/IP、DDS、CAN 和 VSS 在网关处转换，不让业务节点自行实现协议。
- 商业 AUTOSAR Adaptive 栈可以替换平台服务，但保持 ROS 2 技能和数据接口稳定。

## 5. 目标逻辑架构

```mermaid
flowchart TB
    subgraph Cloud[云端与开发平台]
        Git[代码 / 配置 / 模型]
        CI[CI / SIL / 制品生成]
        Repo[OTA / OCI / 模型仓库]
        Fleet[车队 / 数据平台 / 远程诊断]
        Git --> CI --> Repo
    end

    subgraph Vehicle[车端高性能域控]
        subgraph Boot[可信基础系统]
            Secure[Secure Boot / Measured Boot]
            Yocto[Yocto / BSP / systemd]
            Slots[RAUC A/B / dm-verity]
            Identity[TPM/HSM / Device Identity]
        end

        subgraph Platform[Adaptive-inspired 平台服务]
            Exec[Execution Manager]
            Mode[Mode / State Manager]
            Health[Platform Health Manager]
            Update[Update Manager]
            Persist[Persistency]
            Diag[Diagnostics]
            Time[Time Sync]
            Obs[Log / Metric / Trace]
            Comm[Communication Gateway]
        end

        subgraph L2[L2 数据域]
            Drivers[Sensor Drivers]
            Recorder[Recording Manager]
            Storage[Storage Manager]
            Catalog[Data Catalog / Upload]
            Quality[Data Quality]
        end

        subgraph L4[L4 确定性智驾域]
            Autoware[Autoware / AD Stack]
            VehicleGW[Vehicle Gateway]
            Arbiter[Command Arbiter]
            Safety[Safety Supervisor]
            MRM[Minimal Risk Maneuver]
        end

        subgraph Apps[容器化应用与智能域]
            AppMgr[Kanto / App Manager]
            EMOS[EMOS / EmbodiedAgents]
            AgentGW[Agent Gateway]
            Models[Model Runtime API]
            UI[Web UI / HMI]
            CloudAgent[Cloud / Telemetry Agent]
        end

        Secure --> Yocto --> Slots
        Yocto --> Platform
        Platform --> L2
        Platform --> L4
        AppMgr --> Apps
        Drivers --> Recorder --> Storage --> Catalog
        Drivers --> Autoware
        Autoware --> Arbiter --> Safety --> VehicleGW
        Safety --> MRM
        EMOS --> AgentGW --> Arbiter
        Models --> EMOS
        UI <--> EMOS
        L2 --> Obs
        L4 --> Obs
        Apps --> Obs
    end

    subgraph SafetyIsland[安全 MCU / 独立控制器]
        Classic[AUTOSAR Classic / Safety RTOS]
        WDG[Watchdog / E2E / Final Arbitration]
        Actuator[Steering / Brake / Powertrain]
        Classic --> WDG --> Actuator
    end

    Repo --> Update
    Fleet <--> CloudAgent
    VehicleGW <--> Classic
```

## 6. 硬件部署拓扑

### 6.1 L2 数采设备

```mermaid
flowchart LR
    Sensors[Camera / Radar / LiDAR / CAN / GNSS] --> Edge[RPi 5 / Orin Nano / RB3 Gen 2]
    Edge --> NVMe[Local NVMe / USB SSD]
    Edge --> Network[4G/5G/Wi-Fi/Ethernet]
    Network --> Cloud[数据平台]
```

推荐分工：

- Raspberry Pi 4/5：低成本数采网关、接口和 CI 实机。
- Orin Nano：多摄像头、硬件编解码、轻量视觉数据质量。
- RB3 Gen 2：Qualcomm Camera/ISP/QNN 场景。
- AGX Orin：高带宽多传感器采集和 L4 数据闭环。

### 6.2 L4 域控

```mermaid
flowchart LR
    Sensors[多摄像头 / Radar / LiDAR / GNSS/IMU] --> HPC[Jetson AGX Orin<br/>Yocto + ROS 2 + Autoware]
    HPC --> MCU[Safety MCU<br/>Classic AUTOSAR / RTOS]
    MCU --> Chassis[线控底盘]
    HPC --> Telematics[RB3/RPi/独立 T-Box 可选]
    Telematics --> Cloud[云端与远程运维]
```

AGX Orin 负责高性能计算，安全 MCU 负责最终车辆控制和故障安全。Orin Nano、RB3 或 RPi 可以作为辅助感知、数据或远控网关，但不应形成多个未经仲裁的控车入口。

### 6.3 具身智能设备

```mermaid
flowchart LR
    Perception[Camera / Mic / LiDAR] --> Skills[ROS 2 Skills<br/>Nav2 / Kompass / MoveIt / Autoware]
    Agent[EMOS / VLM / LLM] --> Gateway[Agent Gateway]
    Gateway --> Skills
    Skills --> Safety[Safety Supervisor]
    UI[Human / Web UI] <--> Agent
```

## 7. 构建与制品架构

```mermaid
flowchart LR
    Release[Release<br/>Kirkstone-Humble<br/>Scarthgap-Jazzy]
    BSP[BSP<br/>Tegra / RPi / Qualcomm / QEMU]
    Product[Product<br/>Base / L2 / L4 / Embodied]
    Feature[Feature<br/>Containers / OTA / Security / Dev]

    Release --> Compose[Build Composition]
    BSP --> Compose
    Product --> Compose
    Feature --> Compose

    Compose --> Yocto[Yocto/KAS or Vendor Workspace]
    Yocto --> RootFS[System Image]
    Yocto --> SDK[SDK/eSDK]
    Yocto --> SBOM[SBOM/CVE/License]
    Yocto --> Bundle[RAUC Bundle]

    Apps[Application Sources] --> OCI[OCI Images]
    Models[Model Sources] --> Model[Signed Model Artifacts]
    RootFS --> Manifest[Release Manifest]
    SDK --> Manifest
    SBOM --> Manifest
    Bundle --> Manifest
    OCI --> Manifest
    Model --> Manifest
```

每个 release manifest 必须记录：

- 所有 Git commit 和供应商 manifest revision。
- BSP、firmware、L4T/JetPack 或 Qualcomm Linux 版本。
- Rootfs、OTA、OCI 和模型 digest。
- ROS interface version、车辆接口和标定版本。
- SBOM、许可证、CVE 状态和测试报告。

## 8. 数据链路

```mermaid
flowchart LR
    Sensor[Sensor + HW Timestamp] --> Normalize[Driver / Normalization]
    Normalize --> Realtime[L4 Realtime Topics]
    Normalize --> Record[Recording Policy]
    Record --> MCAP[MCAP / rosbag2]
    MCAP --> Storage[Storage Manager]
    Storage --> Catalog[Metadata / Catalog]
    Catalog --> Upload[Resumable Upload]
    Upload --> Cloud[Cloud Dataset]
    Realtime --> Quality[Data Quality]
    Quality --> Diagnostics[Diagnostics / Alerts]
```

必须贯穿的数据标签：

- 硬件时间戳、系统时间戳、时间质量。
- 设备序列号、标定版本、软件版本和模型版本。
- 车辆状态、ODD、天气/道路场景和故障状态。
- 丢帧、延时、压缩、存储和上传质量。

## 9. 控制与安全链路

```mermaid
flowchart LR
    Planner[Autoware / Planner] --> Arbiter[Command Arbiter]
    Remote[Remote Operator] --> Arbiter
    Agent[Embodied Agent] --> Skill[Validated Skill API] --> Arbiter
    Manual[Driver / Manual] --> MCU[Safety MCU]
    Arbiter --> Safety[Safety Supervisor]
    Safety --> Gateway[Vehicle Gateway]
    Gateway --> MCU
    MCU --> Actuator[Actuators]
    Health[PHM / Diagnostics] --> Safety
    Safety --> MRM[MRM]
```

命令优先级和失效行为必须是确定性的，agent 和云端永远不能绕过 Arbiter、Safety Supervisor 和安全 MCU。

## 10. 更新与安全链路

```mermaid
flowchart TB
    Source[Source / Recipe / Container / Model] --> CI[Build + Test]
    CI --> SBOM[SBOM / CVE / License]
    SBOM --> Sign[Signing Service / HSM]
    Sign --> Repo[System / OCI / Model Repository]
    Repo --> Campaign[Eclipse hawkBit Campaign<br/>+ Uptane/TUF-like metadata]
    Campaign --> Device[Vehicle Update Manager<br/>AUTOSAR UCM Facade]
    Device --> System[RAUC A/B]
    Device --> Apps[Application Manager]
    Device --> Models[Model Manager]
    System --> Report[Inventory / Audit / Rollback Status]
    Apps --> Report
    Models --> Report
```

hawkBit 只承担 Target、Campaign、灰度、暂停和状态控制面，不承担 RAUC 安装、车辆前置条件、跨 ECU 编排或安全回退。当前 `gottaBoy/hawkbit` fork 的专项结论和整改门禁见 `docs/ota-hawkbit-assessment.md`，当前车端 Agent 差距见 `docs/aura-ota-agent-gap-analysis.md`，`aura-ota-agent`、`zota-cli` 与 `mcu-updater` 的联合职责和旁路分析见 `docs/vehicle-ota-service-integration-analysis.md`，RAUC/UCM 的完整闭环设计见 `docs/rauc-ucm-ota-architecture.md`。

当前 L2 数采和 L4 智驾业务服务都以 Docker 方式启动，因此 OTA 采用双通道：Yocto/BSP/Kernel/驱动、容器运行时和 Native 恢复链通过 RAUC A/B 更新，L2/L4 业务镜像通过 OCI Manager 更新。当前 KAS `containers` feature 只有 containerd/runc 基础，与现有 Docker API/CLI 启动方式之间的迁移和兼容计划见 `docs/ota-staged-implementation-plan.md`。

## 11. WSL2 起步策略

当前环境检查结果：

| 项目 | 当前情况 | 判断 |
|---|---|---|
| 系统 | Ubuntu 22.04.5 on WSL2 | 可作为 Yocto 构建主机 |
| CPU | 24 logical CPUs | 充足，初期限制到约 8-12 并行任务 |
| 内存 | 约 15 GiB + 4 GiB swap | 可起步，重型 Autoware 构建需控制并行或增加内存 |
| 磁盘 | WSL ext4 显示约 933 GiB 虚拟余量；Windows 物理盘实际只允许本项目使用 40 GiB | 必须以 40 GiB 硬预算为准，不能相信 `df` 的虚拟上限 |
| KVM | 不可用 | QEMU 使用 TCG，启动较慢但可完成测试 |
| kas | 未安装 | P0 首个动作 |
| bitbake | 未安装 | 由 poky/kas 提供，不需要系统级安装 |
| Docker | Windows CLI 可见但 WSL integration 未启用 | P2 容器 Demo 前再处理 |

WSL2 不承担实车实时性和硬件认证，只承担：

- 构建、QEMU、静态检查和基础 CI。
- ROS 2 接口与业务服务开发。
- 数据回放、仿真和轻量 SIL。
- 制品、SBOM、OTA bundle 和容器生成。

真实驱动、PTP、CAN、GPU/NPU、功耗、温控和 HIL 必须在真实硬件验证。

### 11.1 40 GiB 磁盘安全策略

当前 WSL2 只能作为轻量开发和构建验证节点，不能承担完整 meta-ros、Autoware、多 BSP 和双 release 的本地全量构建。

安全边界：

- 项目目录硬预算：40 GiB。
- 30 GiB：禁止启动新的构建。
- 38 GiB：监控脚本终止正在运行的构建。
- 安装脚本默认只输出计划，必须使用完整确认 token 才能执行 apt。
- 本地构建默认只允许 Scarthgap/Jazzy + qemuarm64 + base + 可选 `wsl2` feature。
- ROS 2、容器、OTA、Jetson/RPi/Qualcomm BSP 和 Autoware 构建默认阻止。
- WSL `df` 只用于观察虚拟文件系统，不能作为 Windows 物理盘安全判断。

实践层级：

1. 安装标准主机依赖和仓库内 kas venv，不安装 Docker、不修改 Windows 设置。
2. 优先执行 checkout 和 BitBake parse，验证 layers、recipes 和配置组合。
3. 只有磁盘 guard 允许时才尝试 QEMU base image，并启用 `rm_work`。
4. Vehicle Data Spine 的应用代码和单元测试可继续在 WSL2 开发。
5. ROS 2 完整镜像、Autoware 和多 BSP 构建迁移到外置 SSD、远程 Linux builder 或 CI 构建节点。

清理 Linux 文件会释放 ext4 内部空间，但 WSL 的稀疏 VHDX 不一定立即把空间归还 Windows。项目脚本只清理已知生成目录，不会自动压缩、调整或操作 VHDX。

## 12. 最小有价值 Demo

第一个 Demo 不选择“Hello World”，而选择 **Vehicle Data Spine**：一个同时验证 Yocto、ROS 2、AUTOSAR-inspired 平台服务和 L2 数采价值的最小系统。

### 12.1 Demo 组成

```mermaid
flowchart LR
    Sensor[Simulated Vehicle Sensor] --> ROS[ROS 2 Topics]
    State[Mode Manager<br/>Startup/Running/Degraded] --> ROS
    Health[Platform Health Manager] --> ROS
    ROS --> Recorder[Recording Manager]
    Recorder --> MCAP[MCAP File + Metadata]
    Exec[systemd Execution Manager] --> Sensor
    Exec --> State
    Exec --> Health
    Exec --> Recorder
```

组件：

- `demo-vehicle-sensor`：发布速度、转角、IMU 和时间质量。
- `demo-mode-manager`：Startup、Running、Degraded、Shutdown 状态。
- `demo-health-manager`：监控心跳和 deadline，节点失败时进入 Degraded。
- `demo-recording-manager`：按 profile 录制数据并生成 metadata。
- systemd unit：管理启动顺序和自动恢复。

### 12.2 对标价值

| Demo 能力 | 对标能力 |
|---|---|
| systemd 服务启动与恢复 | AUTOSAR Execution Management |
| 显式平台状态机 | AUTOSAR State Management |
| 心跳、deadline、降级 | AUTOSAR PHM/WdgM |
| ROS 2/DDS 通信 | Adaptive Communication Management 的开源实现路径 |
| MCAP 数据与 metadata | L2 数采主链路 |
| 日志和诊断 | Log and Trace / Diagnostics |
| Yocto image + SBOM | 可重复产品构建和供应链 |

### 12.3 验收标准

1. Scarthgap/Jazzy QEMU 镜像可从干净环境构建。
2. QEMU 无 KVM 情况下可启动并进入 systemd multi-user target。
3. 四个 Demo 服务自动启动并有明确依赖顺序。
4. 可观察速度、转角、IMU、模式和 diagnostics topics。
5. 连续录制 10 分钟，MCAP 可读取且 metadata 完整。
6. 强制终止 sensor 节点后，health manager 在 deadline 内报告故障并切换 Degraded。
7. systemd 按策略重启节点，状态恢复过程有日志和计数。
8. 镜像发布目录包含构建版本、SBOM、许可证和测试结果。

## 13. 拼图式实践路线

```mermaid
flowchart LR
    D0[D0 主机与可重复构建] --> D1[D1 Vehicle Data Spine]
    D1 --> D2[D2 容器应用生命周期]
    D2 --> D3[D3 RAUC A/B OTA]
    D3 --> D4[D4 RPi/Orin L2 实机数采]
    D4 --> D5[D5 Autoware L4 + Safety Gateway]
    D5 --> D6[D6 EMOS Agent Gateway]
    D6 --> D7[D7 多芯片与量产加固]
```

### D0：主机与可重复构建

- 安装 Yocto 主机依赖和 kas。
- 先完成 Scarthgap/Jazzy checkout 和 BitBake parse。
- 在 40 GiB guard 允许时尝试 QEMU ARM64 base image；超限则转移到外置盘或远程 builder。
- 固定 commit，生成 build manifest。
- 加入最小 CI、SBOM、license 和 CVE 输出。

### D1：Vehicle Data Spine

- 实现四个 Demo 服务。
- 加入 ROS 2、systemd、MCAP 和 diagnostics。
- 加入故障注入和 QEMU 自动测试。

### D2：容器应用生命周期

- 保持数据采集核心原生。
- 将 Web UI/数据查看器放入 OCI 容器。
- 引入 Kanto 或最小 app manager。
- 验证 desired state、崩溃重启、版本切换和资源限制。

### D3：系统 OTA

- 建立 QEMU 双 rootfs slot。
- 生成 RAUC bundle、签名和版本策略。
- 实现最小 UCM Facade、Action Journal 和 Feedback Outbox。
- 实现重启后恢复、独立健康确认和 `mark-good/mark-bad`。
- 测试升级、回滚、断电、重复 Action、断网和错误 bundle。
- 补充 Uptane/TUF 风格元数据与 campaign 模拟。

### D4：L2 实机数采

- 第一块板优先 Raspberry Pi 4/5，降低 BSP 和 GPU 复杂度。
- 接入 SocketCAN、USB camera、GNSS/IMU 或模拟设备。
- 验证时间、NVMe/SSD、长稳、上传和数据质量。
- 再迁移 Orin Nano、AGX Orin、RB3 Gen 2。

### D5：L4 智驾与安全网关

- AGX Orin + Autoware/AWSIM。
- 实现 Vehicle Gateway、Mode Manager、Command Arbiter、Safety Supervisor。
- 软件模拟安全 MCU，再连接真实 MCU/线控底盘。
- 建立 SIL/HIL、MRM 和故障注入。

### D6：具身智能

- EMOS/EmbodiedAgents 容器化。
- 实现 Agent Gateway 和技能白名单。
- 首先开放查询、诊断解释和任务建议。
- 最后开放有限、可取消、有人工确认的动作技能。

### D7：量产加固

- Secure Boot、TPM/HSM、SROS2、SELinux/AppArmor。
- SBOM/CVE、签名、Uptane、审计和密钥生命周期。
- 多 BSP release gate、真实板 CI、性能和热设计验证。
- 对 ISO 26262、ISO 21434、R155/R156 建立证据映射。

## 14. 拼图依赖规则

后续每增加一个模块，都必须回答：

1. 它属于安全岛、原生确定性域还是容器应用域？
2. 它对应哪个 AUTOSAR/SDV/ROS 2 能力？
3. 它的接口、状态、健康、权限和更新方式是什么？
4. 它在哪些 release、BSP 和 product 上启用？
5. 它如何测试、故障注入、回滚和观测？
6. 它新增哪些 SBOM、CVE、许可证和合规证据？

不能回答这些问题的组件不进入产品镜像。

## 15. 当前架构决策

| ADR | 决策 |
|---|---|
| ADR-001 | Kirkstone/Humble 仅维护存量；Scarthgap/Jazzy 为开发主线 |
| ADR-002 | 采用 AUTOSAR-aligned，而非宣称 AUTOSAR-compliant |
| ADR-003 | 量产 L4 使用安全 MCU + Linux HPC 双域架构 |
| ADR-004 | 安全和确定性服务原生部署，高变化智能应用容器化 |
| ADR-005 | Qualcomm 使用供应商 manifest，统一产品层而非强行统一 BSP 拉取方式 |
| ADR-006 | RAUC、OCI 和模型使用三条独立更新通道和统一 release manifest |
| ADR-007 | EMOS 只能通过 Agent Gateway 和白名单技能调用车辆能力 |
| ADR-008 | 第一个 Demo 是 Vehicle Data Spine，不是完整 Autoware 或大模型 |
| ADR-009 | 中国强制国标和监管要求通过可追溯 release gates 进入工具链，工具链证据不等同于认证结论 |
| ADR-010 | 软件架构采用 C4 Context/Container/Component/Code，并补充 Dynamic、Development 和 Deployment 视图 |
| ADR-011 | AUTOSAR 仅作为车规能力基线；37 个 SDV 模块按直接能力、Adapter、上层应用、安全岛和车外扩展分类 |

## 16. 参考资料

- AUTOSAR standards: <https://www.autosar.org/standards>
- AUTOSAR Adaptive Platform: <https://www.autosar.org/standards/adaptive-platform>
- AUTOSAR Classic Platform: <https://www.autosar.org/standards/classic-platform>
- AUTOSAR module benchmark: `docs/autosar-module-benchmark.md`
- Eclipse S-CORE: <https://eclipse-score.github.io/score/main/>
- Eclipse S-CORE project: <https://projects.eclipse.org/projects/automotive.score>
- COVESA vsomeip: <https://github.com/COVESA/vsomeip>
- Eclipse Leda: <https://eclipse-leda.github.io/leda/>
- EWAOL: <https://ewaol.docs.arm.com/>
- Open AD Kit: <https://autowarefoundation.github.io/openadkit-docs/>
- Automotive Grade Linux: <https://docs.automotivelinux.org/>
- Autoware: <https://autowarefoundation.github.io/autoware-documentation/>
- Eclipse Kanto: <https://eclipse.dev/kanto/>
- Eclipse KUKSA: <https://eclipse-kuksa.github.io/kuksa-website/>
- Uptane: <https://uptane.org/>
- RAUC: <https://rauc.readthedocs.io/>
