# 全局差距分析与行业方案对标

分析日期：2026-08-08

## 1. 执行结论

当前仓库已经具备一个正确的**构建架构骨架**：

- 区分 Kirkstone/Humble 存量线与 Scarthgap/Jazzy 主线。
- 按 release、BSP/machine、product、feature 组合构建。
- 区分 L2 数采、L4 智驾和具身智能产品。
- 初步划分原生确定性域和容器化智能应用域。
- 对 Jetson、Raspberry Pi、Qualcomm BSP 采用不同接入策略。

但它距离“可运行平台”还有明显距离，当前最准确的定位是：

> **架构和配置框架已建立，核心产品能力、量产基础设施和验证闭环尚未实现。**

全局看，最需要补齐的不是更多硬件 YAML，而是以下八个闭环：

1. 可重复构建与发布闭环。
2. L2 数据采集与数据治理闭环。
3. L4 车辆控制与安全监管闭环。
4. 容器应用生命周期闭环。
5. 系统、应用和模型 OTA 闭环。
6. 车辆数据模型、诊断与遥测闭环。
7. 安全、供应链与法规证据闭环。
8. 仿真、SIL/HIL、性能和回归验证闭环。

## 2. 对标对象

### 2.1 Eclipse Leda

借鉴重点：

- Eclipse Kanto 容器期望状态和应用生命周期管理。
- KUKSA.val/VSS 车辆数据代理。
- 系统 OTA、遥测、日志和设备管理的整体集成。
- 云端与车端组件之间的参考接口。

注意：Eclipse Leda 的公开发行资料和底层 Yocto 组合已经明显落后于本项目计划使用的 Scarthgap/Jazzy，采用前还需单独核实各组件的维护状态。因此它适合作为架构参考，不应直接成为 2026 年新产品的发行版基线。

### 2.2 SOAFEE EWAOL

借鉴重点：

- Arm64 边缘/汽车工作负载参考系统。
- 容器、虚拟化、设备透传和混合关键性工作负载隔离。
- Xen、KVM、VirtIO 等基础设施组合。
- 面向云原生开发方式的车端运行环境。

注意：EWAOL 当前公开支持版本仍以 Kirkstone 为基础，并已处于生命周期末端。应借鉴其分层和测试思路，而不是把 EWAOL distro 直接叠加到 Scarthgap 产品。

### 2.3 Open AD Kit / SOAFEE Autoware Blueprint

借鉴重点：

- Yocto/EWAOL 基础系统与容器化 Autoware 的分离。
- 将感知、定位、规划等拆成可独立部署的容器组件。
- x86_64、Arm64 和云端环境之间的工作负载一致性。
- Zenoh 等跨节点通信与远程开发方式。

这是本项目 L4 路线最接近的直接参考，但需要替换已老化的 EWAOL 基线，并重新适配 Scarthgap/Jazzy、Jetson 和 Qualcomm BSP。

### 2.4 Automotive Grade Linux

借鉴重点：

- `meta-agl` 的 feature/template/profile 组织方式。
- 面向多个硬件 BSP 的统一 distro 和 CI 策略。
- HMI、应用框架、车辆服务和安全特性的组合方式。
- QA 镜像、ptest、LAVA/真实硬件自动测试的工程文化。

AGL 更偏座舱和车辆应用平台，不直接提供 L4 智驾算法，但在 Yocto 产品化、硬件认证和测试方面成熟度高。

### 2.5 Autoware

借鉴重点：

- ROS 2 原生的感知、定位、规划、控制和车辆接口分层。
- system monitor、diagnostics、故障处理和最小风险状态。
- 场景仿真、数据回放、性能评估和接口规范。
- ODD、车辆接口和安全设计先于上层智能。

Autoware 是 L4 功能域的主要对标对象；EMOS/EmbodiedAgents 应位于 Autoware 或确定性技能栈之上，而不是与其争夺控制权。

### 2.6 Yocto Project

借鉴重点：

- `create-spdx` 生成 SPDX/SBOM。
- `cve-check` 和漏洞状态管理。
- license manifest 和源代码合规交付。
- reproducible builds 和构建历史。
- `ptest`、testimage、SDK/eSDK 和发布制品管理。

这些能力大多已经存在于 Yocto，本项目缺的是产品策略、CI 接入和发布门禁。

### 2.7 Uptane + RAUC

借鉴重点：

- RAUC 负责设备端签名 bundle、A/B slot 安装、bootloader 交互和回滚。
- Uptane 负责汽车 OTA 仓库角色、元数据、密钥隔离、防回滚、防冻结和供应链攻击模型。

只有 RAUC 客户端不等于完整汽车 OTA。量产方案还需要制品仓库、目标分配、密钥体系、车辆清单、安装编排、状态回传和 Uptane/TUF 等价安全机制。

### 2.8 COVESA VSS / Eclipse KUKSA

借鉴重点：

- VSS 提供标准化车辆信号树和语义命名。
- KUKSA Data Broker 提供 VSS 数据访问、权限和订阅接口。
- ROS 2、CAN、云端、HMI、诊断和 agent 不直接互相耦合私有信号定义。

它适合成为 L2/L4/具身智能共享的车辆数据面，但不应替代实时车辆控制总线。

## 3. 当前成熟度评估

采用以下等级：

| 等级 | 含义 |
|---|---|
| M0 | 尚未设计 |
| M1 | 已有架构或占位配置 |
| M2 | 可在 QEMU/单板运行的 PoC |
| M3 | 多板复用、自动测试、可重复发布 |
| M4 | 量产候选，有安全、运维和合规证据 |

| 能力域 | 当前 | 目标 | 差距判断 |
|---|---:|---:|---|
| 多版本构建矩阵 | M1 | M3 | 有 YAML/脚本，没有真实构建和 commit 锁定 |
| BSP 集成 | M1 | M3 | 有 machine 组合，没有板级 bbappend、驱动和镜像验证 |
| ROS 2 基础镜像 | M1 | M3 | 仅 packagegroup 占位，没有 RMW/QoS/发现配置 |
| L2 数采 | M0-M1 | M4 | 没有 recorder、时间、存储、上传和数据质量实现 |
| L4 智驾 | M0-M1 | M4 | 没有 Autoware、自研栈、车辆接口和安全监管实现 |
| 具身智能 | M1 | M3 | 有边界设计，没有技能 API、agent gateway 和容器 |
| 容器运行时 | M1 | M3 | 可选 layer 已配置，没有应用生命周期、镜像签名和资源策略 |
| 系统 OTA | M1 | M4 | 仅加入 RAUC 包，没有分区、bundle、签名和回滚测试 |
| 应用/模型 OTA | M0 | M4 | 没有 Kanto/等价控制面和模型制品治理 |
| 车辆数据模型 | M0-M1 | M3 | 文档提及 KUKSA/VSS，没有 broker、权限和 ROS bridge |
| 网络与时间 | M0-M1 | M4 | 有设计要求，没有 PTP、PPS、TSN、DDS 域配置 |
| 安全与供应链 | M0-M1 | M4 | 没有 secure boot、SBOM、CVE、签名和密钥管理实现 |
| 可观测性与诊断 | M0-M1 | M4 | 没有统一 metrics/log/trace/DTC 数据模型 |
| 仿真与测试 | M0 | M4 | 没有 testimage、SIL、HIL、回放和性能门禁 |
| CI/CD 与发布 | M0 | M4 | 没有流水线、制品仓库、BOM 和发布准入规则 |

## 4. 横向对标矩阵

| 能力 | 当前仓库 | Eclipse Leda | EWAOL/Open AD Kit | AGL | Autoware |
|---|---|---|---|---|---|
| Yocto 产品化 | 配置骨架 | 完整参考镜像 | 完整参考镜像 | 成熟 distro/profile | 非主要职责 |
| ROS 2 | meta-ros 占位 | 非核心 | Autoware 容器使用 | 可集成 | 原生核心 |
| 多硬件 BSP | 设计覆盖 5 类板 | 参考板有限 | Arm64/x86 参考 | 广泛 BSP | 主要依赖 Ubuntu/容器 |
| 容器运行时 | containerd 占位 | Kanto 管理 | Docker/containerd | 应用框架 | 可容器化 |
| 应用期望状态 | 缺失 | 有 | 部分 | 有应用管理 | 非主要职责 |
| 系统 OTA | RAUC 占位 | 有集成 | 参考能力 | 产品化能力 | 非主要职责 |
| 应用 OTA | 缺失 | Kanto | 容器部署 | 应用框架 | 非主要职责 |
| VSS 数据面 | 缺失 | KUKSA | 可组合 | 车辆服务 | 车辆接口自有 |
| L2 数采 | 只有产品定义 | 基础遥测 | 非重点 | 非重点 | rosbag/回放能力 |
| L4 栈 | 缺失 | 无 | Autoware Blueprint | 无 | 完整核心 |
| 虚拟化/混合关键性 | 缺失 | 部分 | 核心能力 | 可选 | 非主要职责 |
| 安全机制 | 文档边界 | 基础设施级 | 隔离级 | 平台安全 | 驾驶功能级 |
| CI/真实硬件测试 | 缺失 | 参考 CI | Blueprint CI | 成熟 QA | 仿真/场景测试 |
| 具身智能 | 架构占位 | 无 | 无 | 无 | 无直接 agent 层 |

本项目的差异化机会是：

> 将 AGL/Leda 的车端产品化能力、Open AD Kit 的容器化 Autoware、meta-ros 的可复现 ROS 2 构建，以及 EMOS 的具身智能编排统一到一套多 BSP 产品框架中。

## 5. 必须补齐的架构模块

### 5.1 可重复构建与发布清单

当前所有上游配置仍使用 branch，必须增加：

- 每个发行组合的固定 commit 清单。
- Jetson 的 meta-tegra、L4T、CUDA/TensorRT 对应表。
- Qualcomm Linux manifest revision 和 proprietary artifact 校验和。
- Raspberry Pi kernel、firmware、bootloader 对应表。
- `kas` lock 或等价版本冻结机制。
- 离线 source mirror、DL_DIR、SSTATE_DIR 和内部二进制镜像。
- SDK/eSDK、容器、模型和 OTA bundle 的统一 release manifest。

建议新增：

```text
releases/
├── kirkstone-humble/<product-version>.lock.yml
├── scarthgap-jazzy/<product-version>.lock.yml
└── manifests/<product-version>.json
```

### 5.2 正式 distro 层

当前使用 `poky` distro 和 `local_conf_header`，适合 PoC，不适合长期产品治理。需要增加 `my-autodrive.conf`：

- systemd、包格式、locale、日志和网络策略。
- Wayland/headless、Bluetooth、Wi-Fi、virtualization 等 feature policy。
- 默认 RMW、DDS discovery 和安全配置。
- compiler hardening、FORTIFY、PIE、RELRO、stack protector。
- read-only rootfs、overlayfs、持久化目录和 factory reset。
- product/version/os-release 标识。

### 5.3 L2 数据采集平台

需要新增真实组件：

- `time-sync-manager`：PTP、GNSS PPS、时间质量状态。
- `sensor-manager`：设备发现、标定版本、启动顺序和健康状态。
- `recording-manager`：rosbag2/MCAP、topic profile、QoS、snapshot、切包。
- `storage-manager`：NVMe 健康、容量水位、循环覆盖、断电一致性。
- `data-catalog-agent`：VIN/设备/软件/标定/场景元数据。
- `upload-agent`：断点续传、限速、网络策略、加密和重试。
- `data-quality-agent`：丢帧、时间偏差、带宽、图像质量和传感器遮挡。

还需要定义：

- Topic 白名单与不同产品的采集 profile。
- 原始数据、标准化数据、诊断数据的 schema。
- 数据脱敏、加密、保留期限和删除策略。
- 每小时数据量、CPU、内存、NVMe 写放大和网络带宽预算。

### 5.4 L4 安全控制面

在 Autoware/自研栈之外必须独立实现：

- `vehicle-gateway`：CAN/以太网/线控协议与 ROS 2 的唯一可信入口。
- `safety-supervisor`：心跳、deadline、状态一致性和故障升级。
- `mode-manager`：Manual、Standby、Autonomous、Degraded、MRM。
- `command-arbiter`：人工、远控、自动驾驶、具身 agent 命令仲裁。
- `operational-design-domain`：区域、天气、道路、传感器和地图条件。
- `minimal-risk-maneuver`：安全停车、靠边、停车保持和远程接管。
- 独立 E-stop、看门狗和执行器超时链路。

EMOS、VLM、云端和 Web UI 只能通过 `command-arbiter` 与白名单技能进入车辆域。

### 5.5 容器应用生命周期

`meta-virtualization + containerd` 只提供运行基础，还缺：

- 应用 desired state 和部署控制器，可选 Eclipse Kanto 或自研等价组件。
- OCI registry、镜像签名、digest 锁定和回滚。
- 容器资源配额、CPU affinity、memory/IO limits。
- 设备节点和 GPU/NPU 权限白名单。
- seccomp、SELinux/AppArmor、只读 rootfs、capability drop。
- 启动顺序、健康检查、故障退避和依赖关系。
- 离线场景下的本地 desired state 和恢复行为。

### 5.6 完整 OTA 体系

需要区分三类制品：

| 制品 | 更新机制 | 回滚方式 |
|---|---|---|
| Boot/kernel/rootfs/基础 ROS | RAUC A/B | bootloader slot rollback |
| 容器应用 | Kanto/等价应用管理 | previous OCI digest |
| AI 模型/地图/标定 | 独立内容制品管理 | previous signed artifact |

必须增加：

- Uptane/TUF 等价元数据和密钥角色。
- ECU/车辆 inventory、campaign、灰度、依赖和安装窗口。
- 防降级、防冻结、签名过期和离线车辆处理。
- 断电、空间不足、网络中断和跨版本迁移测试。
- R155/R156 所需的软件版本、变更和更新审计记录。

### 5.7 车辆数据面与诊断

需要建立三层接口：

1. **实时控制接口**：ROS 2/共享内存/CAN，不经 KUKSA。
2. **车辆信号接口**：KUKSA/VSS，服务 HMI、云、agent 和诊断。
3. **诊断与维修接口**：UDS/DoIP、DTC、SOVD 或产品等价接口。

建议新增：

- CAN/DBC 到 VSS 的映射和版本管理。
- ROS 2 到 VSS 的受控 bridge。
- 信号权限、采样率、历史值和质量标记。
- DTC、软件版本、容器状态、传感器健康和模型版本的统一诊断树。

### 5.8 网络、DDS 和时间

需要形成明确的车内通信设计：

- DDS vendor 选择与默认 QoS profile。
- DDS domain、partition、multicast 和 discovery server 策略。
- SROS2/DDS Security 身份、权限和证书轮换。
- 点云/图像采用共享内存、iceoryx 或硬件优化传输。
- 跨 ECU 使用 DDS Router/Zenoh bridge，避免无边界的 ROS graph。
- PTP grandmaster、GNSS PPS、holdover 和时间失锁处理。
- TSN/VLAN/QoS、诊断网和管理网隔离。

### 5.9 安全与软件供应链

需要从“配置项”升级为发布门禁：

- Secure Boot、Measured Boot、TPM/HSM 和设备身份。
- dm-verity/只读根文件系统、加密持久化分区。
- SPDX SBOM、license manifest、源代码交付清单。
- CVE 扫描、影响分析、豁免到期和修复 SLA。
- recipe source checksum、内部 mirror 和供应链签名。
- OCI image、模型、地图、标定和 OTA bundle 签名。
- 管理端口、调试接口和工程镜像的生产禁用规则。
- ISO 21434 threat analysis 与 UNECE R155/R156 证据映射。

### 5.10 可观测性与资源治理

需要统一而不是各节点自行上报：

- logs：journald、容器日志、限额、持久化和远程导出。
- metrics：CPU、GPU/NPU、内存、温度、网络、磁盘、DDS 和 ROS callback。
- traces：LTTng/ros2_tracing、关键感知到控制链时延。
- diagnostics：ROS diagnostics、DTC、设备和应用健康树。
- crash：core dump、容器退出、watchdog reset 和上次启动原因。

每类硬件应定义资源预算：

- boot time。
- cold/warm application startup。
- sensor-to-record latency。
- perception-to-control latency。
- CPU/GPU/NPU utilization ceiling。
- memory high watermark。
- NVMe sustained write 和寿命预算。
- 热降频与功耗状态下的最低能力。

### 5.11 具身智能安全网关

后续具身智能需要增加独立 `agent-gateway`，至少负责：

- 技能注册与版本协商。
- 参数 schema、范围、权限和车辆状态校验。
- deadline、取消、幂等和补偿动作。
- 高风险动作人工确认。
- prompt、模型、工具调用和结果审计。
- 模型超时、离线、幻觉和输出非法时的确定性回退。
- 禁止 agent 直接访问 CAN、执行器设备节点和安全配置。

还缺模型治理：

- 模型 registry、签名、许可证和来源。
- benchmark 数据集、回归样本和红队测试。
- 不同 TensorRT/QNN/ONNX backend 的一致性容差。
- 隐私数据进入云模型前的脱敏和策略判断。

### 5.12 测试与 CI

至少建立五层验证：

| 层级 | 验证内容 |
|---|---|
| Parse/build | BitBake parse、license、CVE、SBOM、reproducibility |
| QEMU | 启动、systemd、网络、ROS 2、容器、OTA 客户端 |
| 单板测试 | 驱动、GPU/NPU、摄像头、CAN、NVMe、温控、功耗 |
| SIL/回放 | rosbag/MCAP、仿真、算法回归、性能和故障注入 |
| HIL/实车 | 线控、E-stop、网络故障、时间失锁、断电 OTA、MRM |

CI 需要矩阵化，但不能每次提交构建所有组合：

- PR：YAML/shell/BitBake parse + 一个 QEMU 主线组合。
- Nightly：两条 release 的 QEMU 和关键板卡增量构建。
- Weekly：全量 BSP、SBOM、CVE、reproducibility、SIL 回归。
- Release：真实硬件、OTA、断电、安全和 HIL 门禁。

## 6. 建议目标架构

```mermaid
flowchart TB
    subgraph Supply[构建与供应链]
        Lock[Commit/Manifest Lock]
        Build[Yocto/KAS/Vendor Build]
        SBOM[SBOM/CVE/License]
        Sign[镜像/容器/模型签名]
        Registry[制品与 OCI Registry]
        Lock --> Build --> SBOM --> Sign --> Registry
    end

    subgraph Device[车端系统]
        Boot[Secure/Measured Boot]
        Slots[RAUC A/B System]
        Runtime[containerd + App Manager]
        Native[Native ROS 2 Deterministic Domain]
        Data[VSS/KUKSA Data Plane]
        Observe[Logs/Metrics/Trace/Diagnostics]
        Boot --> Slots
        Slots --> Runtime
        Slots --> Native
        Native <--> Data
        Runtime <--> Data
        Native --> Observe
        Runtime --> Observe
    end

    subgraph L2[L2 Data Plane]
        Time[PTP/GNSS Time]
        Sensors[Sensor Manager]
        Recorder[rosbag2/MCAP]
        Storage[Storage Manager]
        Upload[Catalog/Upload]
        Time --> Sensors --> Recorder --> Storage --> Upload
    end

    subgraph L4[L4 Safety-Critical Plane]
        AD[Autoware/AD Stack]
        Arbiter[Command Arbiter]
        Safety[Safety Supervisor]
        Gateway[Vehicle Gateway]
        AD --> Arbiter --> Safety --> Gateway
    end

    subgraph Agent[Embodied Agent Plane]
        EMOS[EMOS/EmbodiedAgents]
        AgentGW[Agent Gateway]
        Models[Signed Model Runtime]
        UI[UI/Human Confirmation]
        EMOS --> AgentGW
        Models --> EMOS
        UI <--> EMOS
    end

    Registry --> Slots
    Registry --> Runtime
    Registry --> Models
    Sensors --> AD
    Recorder --> Upload
    AgentGW -->|Whitelisted Skills| Arbiter
```

## 7. 优先级路线图

### P0：让构建骨架成为真实平台

必须先完成：

1. 安装并固定 kas/BitBake 工具环境。
2. 两套 release 的 QEMU base/L2 镜像实际构建和启动。
3. 固定所有上游 commit，建立 release manifest。
4. 创建正式 distro、版本文件和 build metadata。
5. 建立最小 CI：YAML、shell、BitBake parse、QEMU boot。
6. 生成 SBOM、license manifest 和 CVE 报告。

验收门槛：从干净环境和内部 mirror 可重复生成相同版本制品。

### P1：完成 L2 数采 MVP

必须完成：

1. RPi 4/5 或 Orin 的至少两类真实传感器接入。
2. PTP/GNSS 时间质量监控。
3. rosbag2/MCAP recorder 和 topic profiles。
4. NVMe 管理、切包、循环覆盖和断电恢复。
5. 数据 catalog、断点上传和远程诊断。
6. 真实板 CI、性能基线和 24/72 小时稳定性测试。

验收门槛：连续录制期间无静默丢帧，时间、数据质量和软件版本均可追溯。

### P2：完成 SDV 运维与安全基础

必须完成：

1. RAUC A/B、签名、断电恢复和 boot rollback。
2. containerd + Kanto/等价应用管理。
3. OCI 签名、资源限制、设备权限和容器健康检查。
4. KUKSA/VSS 数据面与 ROS bridge。
5. Secure Boot、只读 rootfs、SBOM/CVE 发布门禁。
6. 统一 logs/metrics/traces/diagnostics。

验收门槛：系统、应用和模型均能独立安全更新并可靠回滚。

### P3：完成 L4 与具身智能闭环

必须完成：

1. Autoware/自研 L4 组件及车辆接口。
2. Safety Supervisor、Mode Manager、Command Arbiter 和 MRM。
3. SIL/HIL、场景回放、性能和故障注入门禁。
4. EMOS/EmbodiedAgents 容器和 agent gateway。
5. 技能白名单、权限、人工确认和审计。
6. TensorRT/QNN/ONNX 多 backend 模型适配和回归测试。

验收门槛：agent 失效、模型超时、网络中断或容器崩溃均不会破坏确定性驾驶与安全停车能力。

## 8. 当前最值得先做的五项工作

如果只选择五项，建议顺序是：

1. **真实构建**：跑通 Scarthgap/Jazzy QEMU base 和 L2 镜像。
2. **正式 distro 与锁版本**：结束长期依赖 branch 和 `local.conf` 拼接的状态。
3. **L2 recorder MVP**：时间、rosbag2/MCAP、NVMe、metadata、诊断。
4. **CI + SBOM/CVE**：从第一天开始积累可追溯交付证据。
5. **RAUC QEMU A/B PoC**：先验证完整升级和回滚，再适配各 BSP。

暂时不应优先：

- 直接把完整 Autoware、EMOS 和大模型同时塞入镜像。
- 为每块板单独复制一套产品 recipes。
- 在未完成时间、车辆网关和 Safety Supervisor 前开放 agent 控车。
- 在没有应用控制面的情况下，把“安装了 containerd”视为已经具备 SDV 能力。
- 在没有仓库安全、campaign 和审计的情况下，把“安装了 RAUC”视为完整 OTA。

## 9. 建议新增仓库模块

```text
meta-my-autodrive/
├── conf/distro/my-autodrive.conf
├── recipes-core/release-manifest/
├── recipes-connectivity/time-sync-manager/
├── recipes-data/recording-manager/
├── recipes-data/storage-manager/
├── recipes-data/upload-agent/
├── recipes-vehicle/vehicle-gateway/
├── recipes-vehicle/safety-supervisor/
├── recipes-vehicle/command-arbiter/
├── recipes-sdv/kuksa-databroker/
├── recipes-sdv/app-manager/
├── recipes-observability/telemetry-agent/
├── recipes-security/device-identity/
└── recipes-support/ptest/

services/
├── recording-manager/
├── storage-manager/
├── vehicle-gateway/
├── safety-supervisor/
├── command-arbiter/
├── agent-gateway/
└── model-runtime-api/

ci/
├── kas-matrix.yml
├── qemu-tests/
├── hardware-tests/
├── sil/
└── release-gates/
```

## 10. 上游参考

- Eclipse Leda documentation: <https://eclipse-leda.github.io/leda/>
- Eclipse Leda GitHub: <https://github.com/eclipse-leda>
- Eclipse Kanto: <https://eclipse.dev/kanto/>
- EWAOL documentation: <https://ewaol.docs.arm.com/>
- Open AD Kit: <https://autowarefoundation.github.io/openadkit-docs/>
- Automotive Grade Linux documentation: <https://docs.automotivelinux.org/>
- Autoware documentation: <https://autowarefoundation.github.io/autoware-documentation/>
- Yocto vulnerability management: <https://docs.yoctoproject.org/dev/dev-manual/vulnerabilities.html>
- Yocto SBOM: <https://docs.yoctoproject.org/dev/dev-manual/sbom.html>
- Yocto reproducible builds: <https://docs.yoctoproject.org/test-manual/reproducible-builds.html>
- RAUC: <https://rauc.readthedocs.io/>
- Uptane Standard: <https://uptane.org/standard/uptane-standard>
- COVESA VSS: <https://covesa.global/project/vehicle-signal-specification/>
- Eclipse KUKSA: <https://eclipse-kuksa.github.io/kuksa-website/>
- ROS 2 security design: <https://design.ros2.org/articles/ros2_dds_security.html>
- ROS 2 real-time programming: <https://docs.ros.org/en/jazzy/Tutorials/Demos/Real-Time-Programming.html>
- iceoryx: <https://iceoryx.io/>
- MCAP specification: <https://mcap.dev/spec>
