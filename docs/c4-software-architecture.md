# SDV 平台 C4 软件架构

版本：0.1

日期：2026-08-08

## 1. C4 模型定义

C4 是软件架构的分层表达方法：

1. **C1 System Context**：系统与用户、外部系统的关系。
2. **C2 Container**：系统内部可独立运行或部署的主要单元。
3. **C3 Component**：某个 Container 内部的关键组件和职责。
4. **C4 Code**：组件内部的类、函数、包和代码依赖。

这里的 **Container** 是 C4 术语，表示应用、服务、进程、数据存储或可部署单元，不专指 OCI/Docker 容器。

C4 核心之外，本项目再增加三类视图：

- **Dynamic View**：数据记录、控车、OTA 和发布流程。
- **Development View**：本地开发、远程构建、测试和证据生成。
- **Deployment View**：QEMU、RPi、Jetson、RB3、安全 MCU 和云端的物理部署。

因此，用户所说的“架构图、流程图、开发图、部署图”是正确的交付物组合，但严格来说只有 Context、Container、Component、Code 属于 C4 四层，流程和部署是官方支持的补充视图，开发图是本项目增加的工程视图。

## 2. 架构范围

软件系统名称：**my-meta-ros SDV Platform**

它覆盖：

- Yocto/OpenEmbedded 和多 BSP 嵌入式 Linux。
- ROS 2 Humble/Jazzy、meta-ros 和确定性机器人/智驾能力。
- L2 数据采集、L4 自动驾驶和具身智能。
- AUTOSAR Classic/Adaptive 对接。
- 车辆数据、诊断、云连接、OTA 和应用生命周期。
- 中国国标、功能安全、SOTIF、网络安全、数据和 AI 安全证据。

不直接覆盖：

- 安全 MCU 内部 AUTOSAR Classic BSW 的详细实现。
- OEM 完整云平台、移动 App 和企业数据中台内部实现。
- 具体车型线控底盘和传感器供应商私有协议细节。
- 第三方认证机构的测试系统内部结构。

## 3. C1：System Context

### 3.1 系统上下文图

```mermaid
flowchart LR
    Driver[驾驶员 / 安全员]
    Developer[开发与测试人员]
    Operator[车队与远程运营人员]
    Compliance[法规 / 认证 / 测试机构]

    SDV[my-meta-ros SDV Platform<br/>L2 数采 / L4 智驾 / 具身智能]

    Sensors[摄像头 / Radar / LiDAR<br/>GNSS / IMU / CAN]
    SafetyECU[安全 MCU / AUTOSAR Classic<br/>线控底盘与执行器]
    OEMCloud[OEM 云平台<br/>OTA / 车队 / 数据 / 诊断]
    MapsModels[地图 / 模型 / 标定服务]
    ExternalVehicle[其他 ECU / T-Box / 座舱 / V2X]

    Driver -->|驾驶、确认、接管| SDV
    Developer -->|开发、配置、测试、发布| SDV
    Operator -->|任务、诊断、运营| SDV
    Compliance -->|标准、测试、审核| SDV

    Sensors -->|原始数据与状态| SDV
    SDV -->|受约束车辆命令| SafetyECU
    SafetyECU -->|底盘状态与故障| SDV
    SDV <--> |软件、数据、遥测、OTA| OEMCloud
    MapsModels -->|签名地图、模型、标定| SDV
    SDV <--> |SOME/IP / DDS / CAN / VSS| ExternalVehicle
```

### 3.2 参与者目标

| 参与者 | 主要目标 |
|---|---|
| 驾驶员/安全员 | 知道系统状态、能力边界、故障和接管要求 |
| 开发测试人员 | 可重复构建、仿真、回放、测试和追溯 |
| 车队运营人员 | 车辆健康、任务、OTA、数据和事件管理 |
| 法规/认证机构 | 获得可审计要求、测试、版本和风险证据 |
| 安全 MCU | 接收经过仲裁和校验的命令，保持最终控制权 |
| OEM 云平台 | 管理软件、数据、车辆、证书、模型和运营闭环 |

### 3.3 系统级约束

- 云端、EMOS 和 VLM/LLM 不进入硬实时控制闭环。
- Linux 域控不能绕过 Safety Supervisor、Command Arbiter 和安全 MCU。
- 断网、云故障、agent 故障和容器故障不能破坏基本车辆安全能力。
- 车辆软件、模型、地图、标定和配置均必须版本化、签名和可追溯。
- 所有发布必须经过适用的国标和项目 release gates。

## 4. C2：Container

### 4.1 总体 Container 图

```mermaid
flowchart TB
    subgraph CloudSystem[OEM Cloud / Engineering Cloud]
        DevSecOps[DevSecOps & Compliance Platform<br/>代码、CI、SBOM、CVE、证据]
        Artifact[Artifact & Update Platform<br/>系统、OCI、模型、地图、OTA]
        Fleet[Fleet & Operations Platform<br/>车队、遥测、远程诊断]
        DataCloud[Data & Scenario Platform<br/>数据集、回放、场景、数字孪生]
        AICloud[AI Lifecycle Platform<br/>训练、评估、模型注册]
    end

    subgraph VehicleHPC[Vehicle High Performance Computer]
        TrustedOS[Trusted Base System<br/>Yocto、BSP、systemd、RAUC、安全启动]
        PlatformServices[Platform Services<br/>执行、状态、健康、时间、诊断、持久化]
        Connectivity[Vehicle Connectivity<br/>DDS、SOME/IP、VSS、CAN、云网关]
        L2Data[L2 Data Plane<br/>驱动、记录、存储、质量、上传]
        L4Control[L4 Autonomous Control<br/>Autoware、自研算法、车辆控制安全层]
        AppRuntime[Application Runtime<br/>containerd/Kanto、应用管理]
        AgentPlane[Embodied Agent Plane<br/>EMOS、模型适配、Agent Gateway、UI]
        LocalEvidence[Local Evidence & Observability<br/>日志、指标、追踪、软件清单]
    end

    subgraph SafetyIsland[Safety Island]
        SafetyMCU[Safety MCU Runtime<br/>AUTOSAR Classic / Safety RTOS]
    end

    subgraph PhysicalIO[Vehicle I/O]
        SensorIO[Sensor and Network I/O]
        Actuators[Steering / Brake / Powertrain]
    end

    DevSecOps --> Artifact
    Artifact -->|签名发布制品| TrustedOS
    Artifact -->|OCI / 模型 / 地图| AppRuntime
    Fleet <--> Connectivity
    DataCloud <--> L2Data
    AICloud --> AgentPlane

    TrustedOS --> PlatformServices
    TrustedOS --> AppRuntime
    PlatformServices --> Connectivity
    PlatformServices --> L2Data
    PlatformServices --> L4Control
    AppRuntime --> AgentPlane
    Connectivity --> L2Data
    Connectivity --> L4Control
    SensorIO --> L2Data
    SensorIO --> L4Control
    AgentPlane -->|白名单技能| L4Control
    L4Control -->|受约束命令| SafetyMCU
    SafetyMCU --> Actuators
    SafetyMCU -->|状态与故障| L4Control
    VehicleHPC --> LocalEvidence
    LocalEvidence --> Fleet
```

### 4.2 Container 职责

| Container | 职责 | 主要部署 |
|---|---|---|
| DevSecOps & Compliance | 代码、构建、测试、合规矩阵和发布审批 | 远程 CI/企业平台 |
| Artifact & Update | 制品仓库、签名、campaign 和版本清单 | 云端 |
| Fleet & Operations | 车队、遥测、远程诊断和运营审计 | 云端 |
| Data & Scenario | 数采数据、场景、回放、SIL 和数字孪生 | 云端/服务器 |
| AI Lifecycle | 数据集、训练、评估、模型和安全证据 | 云端 GPU 平台 |
| Trusted Base System | BSP、Yocto、启动链、根文件系统和系统 OTA | 车端原生 |
| Platform Services | Adaptive-inspired 平台公共服务 | 车端原生 |
| Vehicle Connectivity | 车内外通信和协议网关 | 车端原生+少量容器 |
| L2 Data Plane | 传感器、记录、存储和上传 | 车端原生为主 |
| L4 Autonomous Control | 智驾与安全控制软件 | 车端原生 |
| Application Runtime | OCI 应用生命周期和资源约束 | 车端原生运行时 |
| Embodied Agent Plane | agent、VLM/LLM、UI 和工具调用 | 车端容器/远程模型 |
| Safety MCU Runtime | 最终车辆控制、E2E、看门狗和故障安全 | 独立 MCU |

## 5. C3：Component

### 5.1 Trusted Base System 组件图

```mermaid
flowchart TB
    Boot[Boot Chain Manager]
    BSP[BSP and Hardware Abstraction]
    OS[Yocto OS Policy]
    Identity[Device Identity and Key Store]
    SystemUpdate[System Update Manager]
    Storage[Filesystem and Persistent Storage]
    Runtime[systemd Execution Runtime]
    Inventory[Software Inventory]

    Boot --> BSP --> OS
    Boot --> Identity
    OS --> Storage
    OS --> Runtime
    SystemUpdate --> Boot
    SystemUpdate --> Storage
    Inventory --> SystemUpdate
    Runtime --> Inventory
```

组件边界：

- `Boot Chain Manager`：Secure/Measured Boot、slot、启动结果。
- `BSP and Hardware Abstraction`：内核、设备树、firmware、GPU/NPU 和设备驱动。
- `Yocto OS Policy`：distro、包、systemd、只读 rootfs、安全基线。
- `Device Identity`：TPM/HSM、证书和设备身份。
- `System Update Manager`：RAUC、升级前置条件、安装、回滚和状态。
- `Software Inventory`：系统、容器、模型、地图和标定版本。

### 5.2 Platform Services 组件图

```mermaid
flowchart LR
    Execution[Execution Manager]
    Mode[Mode Manager]
    Health[Platform Health Manager]
    Time[Time Sync Manager]
    Persist[Persistency Service]
    Diag[Diagnostic Manager]
    Obs[Observability Agent]
    Policy[Identity and Policy Manager]

    Execution --> Mode
    Execution --> Health
    Time --> Health
    Mode --> Health
    Persist --> Mode
    Diag <--> Health
    Policy --> Execution
    Policy --> Diag
    Health --> Obs
    Mode --> Obs
```

对应能力：

- AUTOSAR Adaptive Execution/State/PHM/Persistency/Diagnostics/Log and Trace。
- systemd、ROS 2 lifecycle、watchdog、诊断和策略的统一封装。
- 向上层提供稳定 API，允许未来替换为商业 Adaptive 栈或 Eclipse S-CORE 组件。

### 5.3 Vehicle Connectivity 组件图

```mermaid
flowchart TB
    Network[Network Manager<br/>Ethernet/VLAN/TSN]
    DDS[DDS and ROS 2 Manager]
    SomeIP[SOME/IP Service Gateway]
    Signal[Vehicle Signal Broker<br/>VSS/KUKSA]
    CAN[CAN and Vehicle Network Gateway]
    CloudGW[Cloud Gateway]
    DiagGW[UDS/DoIP/SOVD Gateway]
    V2X[V2X Gateway]

    Network --> DDS
    Network --> SomeIP
    Network --> CloudGW
    Network --> DiagGW
    Network --> V2X
    CAN --> Signal
    SomeIP --> Signal
    DDS <--> Signal
    Signal --> CloudGW
    Signal --> DiagGW
```

协议转换集中在 gateway，不允许业务节点同时直接处理 CAN、SOME/IP、DDS 和云协议。

### 5.4 L2 Data Plane 组件图

```mermaid
flowchart LR
    SensorMgr[Sensor Manager]
    TimeQuality[Time Quality Monitor]
    Normalize[Data Normalizer]
    Recorder[Recording Manager]
    StorageMgr[Storage Manager]
    Quality[Data Quality Agent]
    Catalog[Metadata Catalog Agent]
    Upload[Upload Agent]

    SensorMgr --> Normalize
    TimeQuality --> Normalize
    Normalize --> Recorder
    Normalize --> Quality
    Recorder --> StorageMgr
    Quality --> Catalog
    StorageMgr --> Catalog
    Catalog --> Upload
```

关键约束：

- 硬件时间戳、系统时间戳和时间质量必须同时保留。
- recorder profile、法定记录器和研发数采需要分离配置。
- Upload Agent 不能阻塞传感器接入和本地记录。

### 5.5 L4 Autonomous Control 组件图

```mermaid
flowchart LR
    Perception[Perception]
    Localization[Localization]
    Prediction[Prediction]
    Planning[Planning]
    Controller[Motion Controller]
    ODD[ODD and Capability Manager]
    Mode[Mode Manager]
    Arbiter[Command Arbiter]
    Safety[Safety Supervisor]
    MRM[Minimal Risk Maneuver]
    VehicleGW[Vehicle Gateway]
    SafetyMCU[Safety MCU Adapter]

    Perception --> Prediction
    Localization --> Planning
    Prediction --> Planning
    ODD --> Planning
    Planning --> Controller
    Controller --> Arbiter
    Mode --> Arbiter
    Arbiter --> Safety
    ODD --> Safety
    Safety --> VehicleGW
    Safety --> MRM
    MRM --> VehicleGW
    VehicleGW --> SafetyMCU
```

控制输出必须经过 Arbiter 和 Safety Supervisor，Autoware、自研算法、远控和 agent 均不能直接访问执行器。

### 5.6 Embodied Agent Plane 组件图

```mermaid
flowchart TB
    EMOS[EMOS / EmbodiedAgents]
    ModelGW[Model Runtime Gateway]
    Memory[Task Memory / Knowledge]
    SkillRegistry[Skill Registry]
    AgentGW[Agent Gateway]
    Human[Human Confirmation]
    UI[Web UI / HMI]
    Audit[Agent Audit]

    ModelGW --> EMOS
    Memory <--> EMOS
    UI <--> EMOS
    EMOS --> SkillRegistry
    SkillRegistry --> AgentGW
    Human --> AgentGW
    AgentGW --> Audit
    AgentGW -->|Validated Action| Control[Control Skill API]
```

Agent Gateway 承担参数 schema、权限、车辆状态、超时、人工确认和审计，EMOS 不直接持有 CAN、执行器或安全配置权限。

### 5.7 Cloud Platform 组件图

```mermaid
flowchart TB
    Source[Source and Requirement Management]
    CI[Build and Verification Orchestrator]
    Evidence[Compliance Evidence Service]
    Registry[Artifact Registry]
    Signing[Signing and Key Service]
    OTA[OTA Campaign Service]
    Fleet[Fleet and Diagnostic Service]
    Data[Data and Scenario Platform]
    Model[Model Lifecycle Service]

    Source --> CI
    CI --> Evidence
    CI --> Registry
    Registry --> Signing
    Signing --> OTA
    Fleet --> OTA
    Fleet <--> Data
    Data --> Model
    Model --> Registry
    OTA --> Evidence
```

## 6. C4：Code

C4 Code 视图不应在架构早期展开整个 Autoware、Yocto 或云平台。它只用于关键自研组件，并尽量从源码自动生成。

第一个 Code 视图聚焦 Vehicle Data Spine Demo：

```mermaid
classDiagram
    class VehicleSensorNode {
        +start()
        +publishVehicleState()
        +publishImu()
        +publishTimeQuality()
    }

    class ModeManager {
        +requestTransition(targetMode)
        +evaluateGuards()
        +publishMode()
    }

    class HealthManager {
        +registerNode(nodeId, deadline)
        +receiveHeartbeat(nodeId)
        +evaluateHealth()
        +requestDegradedMode()
    }

    class RecordingManager {
        +loadProfile(profileId)
        +startRecording()
        +rotateFile()
        +writeMetadata()
    }

    class ReleaseInfo {
        +releaseId
        +softwareVersions
        +calibrationVersions
        +sbomDigest
    }

    VehicleSensorNode --> HealthManager : heartbeat
    HealthManager --> ModeManager : degraded request
    ModeManager --> RecordingManager : recording policy
    RecordingManager --> ReleaseInfo : metadata
```

建议源码包：

```text
services/
├── platform_interfaces/
├── demo_vehicle_sensor/
├── mode_manager/
├── platform_health_manager/
├── recording_manager/
└── release_info/
```

在源码实现后，Code 视图应由 Doxygen、clang tooling、IDE 或静态分析工具生成，手绘图只保留稳定接口和设计意图。

## 7. Dynamic View：运行时流程

### 7.1 L2 数据记录流程

```mermaid
sequenceDiagram
    participant Sensor
    participant Time as Time Sync
    participant Driver
    participant Recorder
    participant Storage
    participant Catalog
    participant Cloud

    Sensor->>Time: hardware timestamp
    Sensor->>Driver: sensor frame
    Time->>Driver: time quality
    Driver->>Recorder: normalized ROS 2 message
    Recorder->>Storage: MCAP chunk + index
    Storage->>Catalog: file closed / health / checksum
    Catalog->>Cloud: metadata and upload request
    Cloud-->>Catalog: upload policy
    Catalog->>Cloud: resumable file upload
```

### 7.2 L4 控制流程

```mermaid
sequenceDiagram
    participant AD as Autonomy Stack
    participant Arbiter as Command Arbiter
    participant Safety as Safety Supervisor
    participant VG as Vehicle Gateway
    participant MCU as Safety MCU
    participant Chassis

    AD->>Arbiter: trajectory/control request
    Arbiter->>Arbiter: mode, permission, age and limit checks
    Arbiter->>Safety: accepted command
    Safety->>Safety: health, ODD and fault checks
    Safety->>VG: bounded vehicle command
    VG->>MCU: E2E protected command
    MCU->>Chassis: actuator command
    MCU-->>Safety: status, counter and fault
    Safety-->>AD: execution and degradation state
```

### 7.3 具身智能技能流程

```mermaid
sequenceDiagram
    participant User
    participant EMOS
    participant AgentGW as Agent Gateway
    participant Human as Human Confirmation
    participant Skill as Validated Skill
    participant Safety

    User->>EMOS: natural-language task
    EMOS->>AgentGW: skill + typed parameters
    AgentGW->>AgentGW: permission, schema and vehicle-state checks
    alt high-risk action
        AgentGW->>Human: confirmation request
        Human-->>AgentGW: approve or reject
    end
    AgentGW->>Skill: execute action
    Skill->>Safety: constrained command request
    Safety-->>Skill: state and result
    Skill-->>AgentGW: result
    AgentGW-->>EMOS: audited outcome
    EMOS-->>User: response
```

### 7.4 OTA 流程

```mermaid
sequenceDiagram
    participant CI
    participant Registry
    participant OTACloud as Eclipse hawkBit Campaign
    participant UpdateMgr as Vehicle Update Manager
    participant RAUC
    participant AppMgr as Application Manager
    participant Boot as Bootloader
    participant Health as Health Supervisor
    participant Inventory

    CI->>Registry: signed system/app/model artifacts
    Registry->>OTACloud: release manifest and metadata
    OTACloud->>UpdateMgr: assignment and signed release metadata
    UpdateMgr->>Inventory: compatibility and precondition check
    alt system update
        UpdateMgr->>RAUC: install signed A/B bundle
        RAUC-->>UpdateMgr: inactive slot prepared
        UpdateMgr-->>OTACloud: proceeding / rebooting
        UpdateMgr->>Boot: controlled reboot
        Boot-->>UpdateMgr: restart on target or fallback slot
        UpdateMgr->>Health: post-boot functional confirmation
        alt health passed
            Health-->>UpdateMgr: commit permitted
            UpdateMgr->>RAUC: mark-good
        else boot or health failed
            Health-->>UpdateMgr: rollback required
            UpdateMgr->>RAUC: mark-bad / retain previous-good
        end
    else application/model update
        UpdateMgr->>AppMgr: switch signed digest
        AppMgr-->>UpdateMgr: health and rollback result
    end
    UpdateMgr->>Inventory: update versions
    UpdateMgr-->>OTACloud: terminal result only after commit or rollback confirmation
```

详细状态机、RAUC Slot、首启确认和 `aura-ota-agent` 改造方案见 `docs/rauc-ucm-ota-architecture.md`。

### 7.5 合规发布流程

```mermaid
sequenceDiagram
    participant Engineer
    participant CI
    participant Evidence
    participant Gate as Release Gates
    participant Board as Release Board
    participant Registry

    Engineer->>CI: signed change and release candidate
    CI->>CI: build, tests, SBOM, CVE, provenance
    CI->>Evidence: publish evidence references and hashes
    Evidence->>Gate: evaluate applicable gates
    Gate-->>Engineer: gaps, failures and pending approvals
    Engineer->>Evidence: close findings or approved risk records
    Evidence->>Board: complete release evidence index
    Board->>Gate: independent approval
    Gate->>Registry: authorize signed release
```

## 8. Development View：开发和工具链

```mermaid
flowchart LR
    Dev[Developer on WSL2<br/>40 GiB hard budget]
    Repo[Git Repository<br/>Code/Config/Requirements]
    Local[Local Lightweight Checks<br/>YAML/Shell/Unit/Architecture]
    Remote[Remote Build and CI<br/>Yocto/SBOM/CVE/SAST/Fuzz]
    SIL[SIL and Scenario Cluster]
    Lab[Hardware Lab<br/>BSP/HIL/OTA/Vehicle]
    Evidence[Evidence and Release Service]
    Registry[Artifact Registry]

    Dev --> Repo --> Local
    Local --> Remote
    Remote --> SIL
    Remote --> Lab
    SIL --> Evidence
    Lab --> Evidence
    Remote --> Evidence
    Evidence --> Registry
```

### 8.1 本地 WSL2

允许：

- C4 和配置模型检查。
- 合规矩阵、需求和发布证据检查。
- shell/Python 单元测试。
- KAS composition、checkout 和 BitBake parse。
- 小型 Demo 源码开发。

默认禁止：

- ROS 2、Autoware、多 BSP 和双 release 全量构建。
- 本地保存大型 sstate、downloads、漏洞库和仿真数据。
- 未经过 40 GiB guard 的构建。

### 8.2 远程 CI

流水线建议：

```text
Architecture/Compliance Check
  -> Source and Requirement Review
  -> BitBake Parse
  -> Build and Unit Tests
  -> SBOM/License/CVE/Provenance
  -> QEMU/Testimage
  -> SIL/Replay/Scenario
  -> Hardware/HIL
  -> Release Gate
  -> Signed Artifact Promotion
```

## 9. Deployment View：部署图

### 9.1 WSL2 + QEMU 开发部署

```mermaid
flowchart TB
    subgraph Windows[Windows Host]
        Disk[Physical System Disk<br/>Project budget max 40 GiB]
        subgraph WSL[WSL2 Ubuntu 22.04]
            Git[Repository]
            Venv[Python venv / kas]
            Guard[Disk Guard]
            Build[Optional Minimal Yocto Build]
            QEMU[QEMU ARM64 TCG]
        end
    end

    Git --> Venv
    Guard --> Build
    Build --> QEMU
    Disk --> WSL
```

只用于 D0/D1，不用于实时性、安全或 BSP 认证。

### 9.2 L2 数采部署

```mermaid
flowchart LR
    Sensors[USB/MIPI Camera<br/>CAN/GNSS/IMU] --> DataPlane
    DataPlane --> LocalDisk[NVMe / SSD]
    Agent --> CloudGW[4G/5G/Wi-Fi/Ethernet]
    CloudGW --> DataCloud[Data Platform]

    subgraph EdgeRuntime[RPi 5 / Orin Nano / RB3 Gen 2]
        Base[Yocto + ROS 2]
        DataPlane[L2 Data Plane]
        Connectivity[Connectivity Services]
        Agent[Upload/Quality Containers]
        Base --> Connectivity --> DataPlane --> Agent
    end
```

### 9.3 L4 域控部署

```mermaid
flowchart LR
    Sensors[Camera/Radar/LiDAR/GNSS/IMU] --> AD
    Safety --> MCU[Safety MCU<br/>AUTOSAR Classic / Safety RTOS]
    MCU --> Actuators[Brake/Steering/Powertrain]
    Apps --> TBox[T-Box / Connectivity ECU]
    TBox --> Cloud[OEM Cloud]

    subgraph HPCSystem[Jetson AGX Orin HPC]
        OS[Yocto + ROS 2]
        AD[Autoware / AD Stack]
        Safety[Arbiter / Safety Supervisor / MRM]
        Apps[Containers / EMOS / UI]
        OS --> AD --> Safety
        OS --> Apps
    end
```

### 9.4 多硬件职责

| 硬件 | 主要职责 | 禁止边界 |
|---|---|---|
| QEMU ARM64 | 配置、接口和基础服务验证 | 不做性能、实时和硬件安全结论 |
| Raspberry Pi 4/5 | L2 网关、数采、机器人原型、硬件 CI | 不直接承担安全关键线控 |
| Orin Nano | 视觉数采、轻量推理、机器人/辅助计算 | 控车必须经过安全 MCU |
| AGX Orin | L4 HPC、多传感器和高性能推理 | 不替代最终安全控制器 |
| RB3 Gen 2 | Qualcomm camera/QNN、边缘网关 | 使用供应商工作区，控车需安全 MCU |
| Safety MCU | 最终仲裁、E2E、看门狗和执行器闭环 | 不承载大模型和复杂应用 |

## 10. C4 与 SDV 能力域的关系

Cloud/Connectivity/Compute/Control 是**业务和平台能力分类**，保存在：

- `config/sdv-capability-domains.yaml`
- `scripts/check-sdv-capabilities.py`

C4 是**软件结构的表达层级**。两者关系：

| SDV 能力域 | C4 中主要出现位置 |
|---|---|
| Cloud | C1 外部系统、C2 云端 Containers、C3 云端组件 |
| Connectivity | C2 Vehicle Connectivity、C3 通信组件 |
| Compute | C2 Trusted Base/Platform/App Runtime、C3 计算组件 |
| Control | C2 L4 Control/Safety MCU、C3 控制组件 |

能力域回答“需要什么能力”，C4 回答“系统如何组织和实现这些能力”。

### 10.1 与 AUTOSAR 能力基线的关系

AUTOSAR 映射是第三个独立维度：

| 模型 | 回答的问题 | 机器可读来源 |
|---|---|---|
| SDV 能力域 | 平台需要哪些业务与技术能力 | `config/sdv-capability-domains.yaml` |
| C4 | 能力由哪些系统、进程、组件和代码实现 | 本文及后续代码模型 |
| AUTOSAR 对标 | 能力与 Adaptive/Classic 的关系、差距和替换边界是什么 | `config/autosar-module-mapping.yaml` |

映射只表达功能关系：

- `direct-capability`：存在接近的 Adaptive 平台服务；
- `adapter-required`：需要协议、类型、状态或权限 Adapter；
- `adaptive-application`：智驾或具身智能上层应用；
- `classic-safety-island`：最终控制与监督位于 Classic ECU 或等效安全 MCU；
- `outside-autosar`：云端、数据、工程和 AI 生命周期扩展。

完整模块职责和实施顺序见 `docs/autosar-module-benchmark.md`。任何 C3 组件落地前都应绑定一个 SDV 模块 ID，并声明上述 AUTOSAR 关系，但不得据此宣称 AUTOSAR 合规。

## 11. C4 与构建产品的关系

| Product | 核心 C2 Containers |
|---|---|
| base | Trusted Base、Platform Services、基础 Connectivity、Local Evidence |
| l2-data | base + L2 Data Plane + Cloud Gateway + Data Cloud |
| l4-autonomy | l2 + L4 Control + Safety MCU + Scenario/AI Cloud |
| embodied | base/控制技能 + Agent Plane + Model Runtime + AI Lifecycle |

KAS 继续使用：

```text
release × BSP/machine × product × feature
```

C4 文档不替代 BitBake/KAS 配置；它为配置中的 product、packagegroup、service 和 container 提供结构和责任依据。

## 12. 图表治理规则

1. C1 保持简单，只展示软件系统、人员和外部系统。
2. C2 只展示可独立部署或运行的单元，不放类和函数。
3. C3 每张图只深入一个 Container，避免形成全系统“蜘蛛图”。
4. C4 只描述关键自研代码，第三方源码通过链接和接口说明引用。
5. Dynamic 图必须对应具体需求、故障处理和测试用例。
6. Deployment 图必须指明硬件、网络、安全边界和更新单元。
7. 图中名称必须与 `config/sdv-capability-domains.yaml`、BitBake recipes 和运行服务保持一致。
8. 每个发布版本冻结 C1/C2，关键架构变更需要 ADR 和影响分析。

## 13. 当前状态与下一步

当前已完成：

- C1 System Context。
- C2 全局 Containers。
- C3 七类关键 Container 组件图。
- 首个 Demo 的概念 C4 Code 图。
- 数据、控车、agent、OTA 和发布 Dynamic 图。
- WSL2、L2 和 L4 Deployment 图。
- Development View。

下一步按顺序实现：

1. 为 D0 固化 Trusted Base System 的 C3 接口和 systemd 服务清单。
2. 为 Vehicle Data Spine 创建真实 ROS 2 packages 后更新 C4 Code 图。
3. 为每个组件建立 requirement ID、owner、update channel、health 和 release gate。
4. 在远程 CI 中将 C4、能力域、AUTOSAR 映射和合规检查作为 PR 门禁。
5. 每完成一个拼图模块，同时更新 C3、Dynamic、Deployment 和证据索引。

## 14. 参考

- C4 model: <https://c4model.com/>
- C4 diagrams: <https://c4model.com/diagrams>
- C4 dynamic diagram: <https://c4model.com/diagrams/dynamic>
- C4 deployment diagram: <https://c4model.com/diagrams/deployment>
