# L2 数采、L4 智驾与具身智能多平台构建架构

调研与设计日期：2026-08-08

## 1. 目标与边界

本方案面向三类可逐步演进的车端产品：

1. **L2 数采平台**：多传感器接入、统一时间、录制、压缩、落盘、回传、诊断。
2. **L4 智驾平台**：在数采基础上增加感知、定位、预测、规划、控制和安全监管。
3. **具身智能平台**：在确定性 ROS 2 技能层之上增加 EMOS/EmbodiedAgents、VLM/LLM、人机交互和任务编排。

构建系统需要同时覆盖：

- Yocto Kirkstone + ROS 2 Humble，用于存量产品和已冻结 BSP。
- Yocto Scarthgap + ROS 2 Jazzy，用于新产品和后续功能开发。
- NVIDIA Jetson AGX Orin、Jetson Orin Nano。
- Raspberry Pi 4、Raspberry Pi 5。
- Qualcomm RB3 Gen 2。
- QEMU ARM64，用于不依赖真实硬件的 CI 和基础镜像验证。

## 2. 生命周期判断

| 组合 | 2026-08 状态 | 项目定位 |
|---|---|---|
| Kirkstone 4.0 + Humble | Kirkstone 上游支持已于 2026-04 结束；Humble 支持到 2027-05 | 存量维护、供应商 BSP 锁定、必要安全补丁回移 |
| Scarthgap 5.0 + Jazzy | Scarthgap 支持到 2028-04；Jazzy 支持到 2029-05 | 当前推荐的新产品基线 |

因此，两条线都保留，但治理方式不同：

- `kirkstone-humble` 是 **legacy-maintenance**：冻结功能、锁定 commit、只接收必要修复。
- `scarthgap-jazzy` 是 **active-lts**：承载新功能、新硬件和具身智能演进。
- 产品支持周期由 Yocto、ROS 2、BSP 和芯片供应商组件中最早结束的一项决定。

## 3. 总体架构

```mermaid
flowchart TB
    subgraph Build[统一构建与发布]
        Matrix[版本/BSP/产品/功能矩阵]
        Kas[kas 构建器]
        Vendor[供应商工作区适配器]
        CI[CI、制品、SBOM、许可证、CVE]
        Matrix --> Kas
        Matrix --> Vendor
        Kas --> CI
        Vendor --> CI
    end

    subgraph Hardware[硬件平台]
        Orin[Jetson AGX Orin / Orin Nano]
        RPi[Raspberry Pi 4 / 5]
        RB3[Qualcomm RB3 Gen 2]
    end

    subgraph Native[原生系统和确定性 ROS 2 域]
        BSP[BSP / Kernel / Drivers]
        Time[PTP / GNSS / 时间同步]
        Sensor[Camera / CAN / Radar / LiDAR / IMU]
        ROS[ROS 2 Humble / Jazzy]
        Record[rosbag2 / MCAP / 数据治理]
        Auto[Autoware / Nav2 / Kompass / ros2_control]
        Safety[Safety Supervisor / Watchdog / E-stop]
    end

    subgraph Apps[容器化应用域]
        EMOS[EMOS / EmbodiedAgents]
        AI[VLM / LLM / 模型适配器]
        UI[Web UI / HMI]
        Cloud[上传、遥测、远程运维]
    end

    Orin --> BSP
    RPi --> BSP
    RB3 --> BSP
    BSP --> Time
    BSP --> Sensor
    ROS --> Record
    Sensor --> Record
    Sensor --> Auto
    Auto --> Safety
    EMOS -->|白名单 Action/Service| Auto
    AI --> EMOS
    UI <--> EMOS
    Cloud <--> Record
```

## 4. 构建模型：四个正交轴

不要为每块板维护一套完整、复制粘贴的构建工程。构建配置按四个轴组合：

```text
release × bsp/machine × product × feature
```

### 4.1 Release 轴

- `kirkstone-humble`
- `scarthgap-jazzy`

Release 配置负责统一锁定：

- poky/OpenEmbedded 分支。
- `meta-openembedded` 分支。
- `meta-ros` 分支和 ROS 2 distro layer。
- 为 `meta-virtualization`、`meta-rauc` 等可选功能层提供一致的 release 选择依据。
- 编译器、Python、systemd 和包格式等基础策略。

### 4.2 BSP/Machine 轴

- `qemuarm64`
- `meta-tegra` + `jetson-agx-orin-devkit`
- `meta-tegra` + `jetson-orin-nano-devkit`
- `meta-raspberrypi` + `raspberrypi4-64`
- `meta-raspberrypi` + `raspberrypi5`
- Qualcomm Linux + `qcs6490-rb3gen2-core-kit`

BSP 配置只处理与硬件有关的内容：

- Kernel、bootloader、firmware、GPU/NPU、多媒体和摄像头驱动。
- 分区布局、设备树、载板、设备节点和硬件加速运行库。
- 不在 BSP 层放产品业务、ROS 应用和云端配置。

### 4.3 Product 轴

- `base`
- `l2-data`
- `l4-autonomy`
- `embodied`

产品配置选择镜像和产品 packagegroup，不复制 BSP recipe。

### 4.4 Feature 轴

- `containers`：containerd/runc，承载高变化应用。
- `ota`：RAUC 客户端基础；具体 slot、bundle 和 bootloader 逻辑仍由 BSP/产品定义。
- `development`：调试和性能分析工具，仅用于工程镜像。
- 后续可增加 `secure-boot`、`read-only-rootfs`、`ptp`、`autoware`、`kanto` 和 `observability`。

`meta-virtualization` 必须跟随具体 Yocto release 选择分支，不能依据 Layer Index 的 `master` 页面推导 LTS 配置：

- Kirkstone/Scarthgap 强依赖 `core`、`meta-oe`、`meta-python`、`meta-networking` 和 `meta-filesystems`。
- `meta-selinux` 与 `meta-webserver` 在这两个 LTS 分支属于推荐依赖，可按产品安全和管理面需求增加。
- Kirkstone/Scarthgap 的 OCI runtime recipes 使用 `containerd-opencontainers` 和 `runc-opencontainers` 名称。
- 因此，本仓库只在启用 `containers` feature 时加入对应分支的 `meta-virtualization`，不让基础镜像承担无关 layer 的解析成本。

## 5. 支持矩阵

| 硬件 | Kirkstone + Humble | Scarthgap + Jazzy | 推荐产品 | 构建入口 |
|---|---|---|---|---|
| QEMU ARM64 | 支持 | 支持 | base/L2 接口和 CI | 标准 kas |
| Jetson AGX Orin | 存量支持，需锁定 L4T/meta-tegra | 推荐，需完成 BSP/GPU 验证 | L4、具身智能、重型数采 | 标准 kas + meta-tegra |
| Jetson Orin Nano | 存量支持，需锁定 L4T/meta-tegra | 推荐，需控制模型和传感器规模 | L2、轻量 L4、具身前端 | 标准 kas + meta-tegra |
| Raspberry Pi 4 | 支持 | 支持 | L2 网关、传感器采集、CI 硬件 | 标准 kas + meta-raspberrypi |
| Raspberry Pi 5 | 不作为本项目 Kirkstone 基线 | 推荐 | L2、机器人底盘、边缘网关 | 标准 kas + meta-raspberrypi |
| Qualcomm RB3 Gen 2 | 仅供应商旧版本冻结维护 | 推荐 Qualcomm Linux Scarthgap 路线 | L2、视觉 AI、轻量机器人/智驾 | 供应商 manifest + 产品层 |

“支持”表示配置路径允许进入集成和验证，不等于未经测试即可量产。每个具体 BSP 版本仍要经过摄像头、GPU/NPU、休眠、温控、网络、存储和 OTA 的板级认证。

## 6. 为什么 RB3 Gen 2 不强行套入通用 kas

Qualcomm Linux 通过协调一致的 manifest 发布 kernel、firmware、芯片专用层、多媒体、AI 和用户空间组件。若在通用 kas 文件里分别追踪这些仓库的分支，会绕开供应商发布边界并增加不可验证组合。

正确策略是：

1. 通过 Qualcomm Linux 的 release manifest 初始化工作区。
2. 选择 `qcs6490-rb3gen2-core-kit` 机器配置。
3. 添加 `meta-my-autodrive`。
4. 添加与基础 Yocto 版本一致的 `meta-ros` layers。
5. 使用同一套产品 packagegroups、容器规范、ROS 接口和 CI 验收项。
6. 将供应商 manifest revision 写入统一制品清单。

这实现的是“产品层、接口和发布流程统一”，而不是不切实际地要求所有芯片采用完全相同的 BSP 拉取方式。

## 7. 产品分层

### 7.1 Base 镜像

Base 是所有硬件的最小公分母：

- systemd、网络、SSH、证书、时区和基础诊断。
- CAN、以太网和常用命令行工具。
- 板级日志、崩溃信息和硬件健康状态。
- 不默认安装大模型、Autoware 和开发工具。

### 7.2 L2 数采镜像

L2 数采不是简单地安装 `rosbag2`，需要形成完整数据链：

```text
Sensor Driver
  -> Hardware Timestamp / PTP / GNSS
  -> ROS 2 zero-copy or optimized transport
  -> Topic policy and QoS
  -> rosbag2 + MCAP/storage plugin
  -> compression/encryption
  -> NVMe retention policy
  -> metadata/index
  -> resumable upload
  -> cloud catalog
```

建议原生部署：

- 传感器驱动、CAN/以太网网关。
- PTP/gPTP、GNSS PPS 和时间质量监控。
- rosbag2 recorder、缓存和落盘守护进程。
- 磁盘健康、掉电保护、写入限速和数据保留策略。

建议容器化：

- 上传器、云端鉴权、脱敏、标签和数据索引代理。
- 高变化的质量检查算法。

### 7.3 L4 智驾镜像

L4 镜像继承 L2 的可观测和回放能力，并增加：

- Autoware 或项目自研感知、定位、预测、规划和控制节点。
- 车辆接口、线控网关、底盘状态机和故障管理。
- Safety Supervisor、看门狗、最小风险状态和硬件急停链路。
- GPU/NPU 模型运行时和硬件优化算子。
- SIL/HIL、场景回放、确定性指标和性能预算。

安全关键控制链应保持原生、最小依赖和明确调度。容器可用于感知模型和非安全关键应用，但不能因为容器方便而模糊故障域和安全边界。

### 7.4 具身智能镜像

具身智能不是替换 L4 或机器人控制栈，而是在其上提供 agent plane：

```text
EMOS / EmbodiedAgents
  -> Skill Registry
  -> Policy / Permission / Human confirmation
  -> ROS 2 Action and Service Gateway
  -> Autoware / Nav2 / Kompass / MoveIt 2 skills
  -> Safety Supervisor
```

推荐容器化：

- EMOS、EmbodiedAgents、Sugarcoat/Web UI。
- ASR、TTS、VLM、LLM 和模型网关。
- 任务记忆、知识库、云端 connector。

推荐原生：

- ROS 2 技能服务。
- 路径/轨迹规划和执行器控制。
- 权限校验、速度/区域约束、超时和取消处理。
- Safety Supervisor。

## 8. 跨芯片 AI 抽象

不能在业务节点中直接散落 TensorRT、QNN 或 CPU 推理代码。建议定义统一模型执行接口：

```text
model-runtime-api
├── tensorrt-backend      # Jetson
├── qnn-backend           # Qualcomm
├── onnxruntime-backend   # RPi/QEMU/CPU fallback
└── remote-backend        # 独立 GPU 节点或云端
```

统一接口至少描述：

- 模型名称、版本、输入输出 schema。
- 图像格式、色彩空间、尺寸和批量策略。
- deadline、优先级、资源预算和超时。
- warm-up、健康检查、降级和 fallback。
- 模型签名、校验和、来源和许可证。

上层 ROS 2 节点只依赖模型能力接口，从而允许同一应用在 Orin、RB3 和 CPU 平台使用不同 backend。

## 9. ROS 2 接口与数据治理

### 9.1 消息契约

建立独立的接口仓库或 recipe：

- `my_vehicle_msgs`
- `my_sensor_msgs`
- `my_diagnostics_msgs`
- `my_skill_msgs`

接口版本独立于实现版本，并维护兼容性策略。L2 和 L4 共享原始/标准化传感器消息、时间质量和诊断接口。

### 9.2 DDS 域划分

建议至少划分：

- 车内实时域：传感器、定位、规划、控制。
- 应用域：EMOS、Web UI、非实时业务。
- 诊断/数采域：rosbag2、日志和遥测。

通过 DDS Router、Zenoh bridge 或显式网关跨域，只暴露需要的数据，避免大带宽图像和点云被 agent/UI 意外订阅。

### 9.3 时间体系

L2 数据能否用于算法训练和事故分析，关键在时间：

- 以 GNSS/PTP grandmaster 或车端统一时钟为源。
- 保存硬件时间戳、系统时间戳和时间质量状态。
- 对摄像头、雷达、LiDAR、CAN 和 IMU 定义允许偏差。
- 时间失锁时必须标记数据，不应静默继续生成“看似正常”的数据包。

## 10. 原生与容器边界

| 组件 | 默认部署 | 原因 |
|---|---|---|
| Kernel/BSP/firmware | 系统镜像 | 与硬件和启动链绑定 |
| 传感器、CAN、执行器驱动 | 原生 | 低时延、设备权限、故障边界 |
| PTP/GNSS 时间同步 | 原生 | 系统级时钟依赖 |
| Safety Supervisor | 原生 | 必须独立于 AI 和应用容器 |
| ROS 2 核心技能 | 原生优先 | 确定性和启动顺序 |
| 感知模型 | 按安全目标决定 | 可容器化，但必须限定资源和接口 |
| EMOS/EmbodiedAgents | 容器 | 依赖变化快、非安全关键 |
| Web UI/云连接 | 容器 | 独立更新和最小权限 |
| 数据上传/索引 | 容器 | 云协议变化快 |

## 11. OTA 与制品策略

采用两条更新通道：

### 系统通道

- RAUC A/B 更新 bootloader 配置、kernel、rootfs、基础 ROS 2 和安全服务。
- 更新频率低，必须签名、可回滚并测试断电恢复。
- Jetson、RPi 和 RB3 的分区、bootloader 和 slot 实现分别适配。

### 应用通道

- Kanto 或等价容器管理更新 EMOS、Web UI、云连接、模型适配器和非关键应用。
- OCI image 以 digest 锁定，配置与密钥独立管理。
- 模型作为独立签名制品管理，不和容器 tag 隐式绑定。

每次发布至少产出：

- 系统镜像和 OTA bundle。
- SDK/eSDK。
- OCI images 和 digest 清单。
- 模型及其校验和。
- SBOM、许可证报告和 CVE 报告。
- Git revisions、kas 配置、供应商 manifest 和构建日志。

## 12. 仓库结构

```text
my-meta-ros/
├── config/
│   └── build-matrix.yaml
├── kas/
│   ├── base.yml
│   ├── releases/
│   ├── bsp/
│   ├── machines/
│   ├── products/
│   └── features/
├── meta-my-autodrive/
│   ├── conf/
│   ├── recipes-core/
│   ├── recipes-bsp/
│   ├── recipes-ros/
│   ├── recipes-containers/
│   ├── recipes-ota/
│   └── recipes-security/
├── containers/
├── ros_ws/
├── emos/
├── scripts/
└── docs/
```

## 13. 当前构建入口

只生成并校验组合，不开始编译：

```bash
./scripts/compose-build.sh \
  --release scarthgap-jazzy \
  --board qemuarm64 \
  --product l2-data
```

Jetson AGX Orin L4 工程镜像：

```bash
./scripts/compose-build.sh \
  --release scarthgap-jazzy \
  --board jetson-agx-orin \
  --product l4-autonomy \
  --feature containers \
  --feature development
```

树莓派 5 具身智能基础镜像：

```bash
./scripts/compose-build.sh \
  --release scarthgap-jazzy \
  --board raspberrypi5 \
  --product embodied \
  --feature containers \
  --feature ota
```

真正调用 kas：

```bash
./scripts/compose-build.sh \
  --release kirkstone-humble \
  --board raspberrypi4 \
  --product l2-data \
  --run
```

RB3 Gen 2 会输出供应商工作区集成提示，而不会执行一个未经验证的通用 kas 构建：

```bash
./scripts/compose-build.sh \
  --release scarthgap-jazzy \
  --board rb3-gen2 \
  --product embodied
```

## 14. 配置冻结与量产治理

当前 KAS 文件使用 release branch，便于架构阶段理解和试构建。进入可重复构建阶段后必须：

1. 将所有仓库固定到经过验证的 commit。
2. 为 Jetson 固定 meta-tegra 与 L4T/JetPack 对应关系。
3. 为 RB3 固定 Qualcomm Linux manifest revision。
4. 为 RPi 固定 firmware、kernel 和 machine 配置。
5. 把容器固定到 digest，把模型固定到校验和。
6. 维护每个产品版本的构建 BOM，不允许 CI 自动追踪分支头部。

## 15. 推荐实施顺序

1. QEMU ARM64：验证两套 release 和四种 image recipe 均可解析、构建和启动。
2. Raspberry Pi 4：完成 L2 数采最小链路和 Kirkstone/Scarthgap 双版本验证。
3. Jetson AGX Orin：完成 Scarthgap/Jazzy GPU、多摄像头、NVMe 和 L4 运行时。
4. Jetson Orin Nano：裁剪同一产品层，建立资源较小的 L2/具身配置。
5. Raspberry Pi 5：验证 Jazzy、机器人底盘、容器和 OTA。
6. RB3 Gen 2：在 Qualcomm Linux 工作区复用产品层、ROS 接口和验收套件。
7. 最后引入 EMOS/EmbodiedAgents，不让上层框架阻塞底层系统和确定性技能成熟。
