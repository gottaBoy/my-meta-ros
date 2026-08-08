# 智驾与具身智能开源项目选型

调研日期：2026-08-08

本文中的 **EMOS** 指 Automatika Robotics 的 Embodied Operating System，以及其 ROS 2 项目 EmbodiedAgents，不是同名论文或其他操作系统项目。

## 1. 结论摘要

最适合本项目的组合不是把所有框架都编入同一个 Yocto 根文件系统，而是划分三类运行域：

1. **基础系统域**：Yocto/OpenEmbedded、BSP、systemd、安全启动、只读根文件系统、RAUC。
2. **确定性 ROS 2 域**：驱动、DDS、`ros2_control`、车辆接口、定位、规划、控制、安全监控。
3. **高变化智能域**：EMOS/EmbodiedAgents、VLM/LLM、Web UI、云连接，优先容器化或放在独立 AI 计算节点。

按结合价值排序：

| 优先级 | 项目组合 | 适用场景 | 结论 |
|---|---|---|---|
| P0 | meta-ros + ROS 2 Jazzy + ros2_control | 所有机器人/车辆 | 必选基础能力 |
| P0 | Autoware Core/Universe | 园区车、Robotaxi、ADAS/AD 原型 | 智驾首选，ROS 2 原生 |
| P0 | Nav2 + Kompass | AMR、低速无人车、配送车 | 具身移动底座首选 |
| P1 | EMOS + EmbodiedAgents | 自然语言交互、语义任务、记忆与编排 | 放在非安全关键上层 |
| P1 | Eclipse Kanto + containerd | 车端应用生命周期管理 | 适合高变化应用部署 |
| P1 | RAUC | A/B 系统 OTA | 适合系统镜像更新 |
| P1 | KUKSA.val + VSS | SDV 车辆信号抽象 | 适合 ROS 2 与车身域解耦 |
| P1 | MoveIt 2 | 移动机械臂、机械臂、作业机器人 | 不应作为普通车辆主规划器 |
| P2 | Open-RMF | 多机器人/车队调度 | 适合作为站端或边缘服务器 |
| P2 | LeRobot / OpenVLA | 模仿学习、VLA 研究 | 训练与推理服务化，不宜直接原生塞入基础镜像 |
| 对照 | Apollo | 完整自动驾驶平台 | Cyber RT/Bazel 栈，和 meta-ros 重合度低 |
| 对照 | openpilot | 量产车型驾驶辅助研究 | 自有系统与消息栈，通常只做网关桥接 |

## 2. 版本基线

### 2.1 推荐组合

| 层 | 推荐版本 | 原因 |
|---|---|---|
| Yocto | Scarthgap 5.0 LTS | 已成熟、支持周期到 2028-04，供应商 BSP 更可能就绪 |
| ROS 2 | Jazzy Jalisco LTS | 支持周期到 2029-05，和 Scarthgap/Wrynose 均有 meta-ros 组合 |
| meta-ros | `scarthgap` + `meta-ros2-jazzy` | 官方支持组合，适合先建立稳定基线 |
| Python | 由 Yocto 统一提供 | 避免目标机通过 apt/pip 漂移系统依赖 |
| 容器 | containerd + Kanto，或 Podman | 隔离快速迭代的智能应用 |
| OTA | RAUC A/B | 更新系统、内核、基础 ROS 2 服务 |

截至调研日期，`meta-ros` 已将 Wrynose 6.0 LTS + ROS 2 Jazzy 列为支持组合。新项目可以评估 Wrynose，但最终选择必须服从目标硬件 BSP、GPU/NPU 驱动和多媒体栈的可用分支，而不是只看 Yocto 生命周期。

### 2.2 Jetson 注意事项

NVIDIA 官方 Jetson 软件栈以 Jetson Linux/JetPack 为主。Yocto 场景通常采用社区维护的 OE4T `meta-tegra`：

- 先选择明确的 Jetson 模块、载板、JetPack/L4T 版本。
- 再选择对应的 `meta-tegra` 分支和 Yocto 分支。
- 验证 CUDA、TensorRT、VPI、摄像头、NVENC/NVDEC、容器 GPU 透传。
- 不要先锁定 Scarthgap/Wrynose，再假设所有 NVIDIA 二进制驱动都能直接兼容。

如果硬件驱动成熟度比系统可复现性更重要，可采用“双节点”架构：安全/实时控制 ECU 使用 Yocto，Jetson 使用官方 Jetson Linux 承载感知和大模型，两者通过以太网、DDS、Zenoh 或受控网关通信。

## 3. meta-sdv、meta-leda 与 Eclipse Leda

### 3.1 名称校准

没有检索到一个与“ADAS/Qt Automotive/Raspberry Pi 集成层”描述完全对应、且被 Yocto/OpenEmbedded 或 Eclipse SDV 官方维护的通用 **meta-sdv** 项目。因此，不应在设计文档中把 `meta-sdv` 当作已确认的标准上游层。它可能是某个厂商、演示仓库或内部层的名字，使用前需明确仓库地址和维护方。

已确认的项目是：

| 名称 | 类型 | 定位 |
|---|---|---|
| Eclipse Leda | SDV 参考发行版/项目 | 预集成 Kanto、KUKSA、OTA、遥测和示例应用 |
| `meta-leda` | Yocto/OpenEmbedded 层集合 | 为 Eclipse SDV 组件提供配方、镜像与参考 BSP |
| Eclipse Kanto | 边缘容器管理 | 管理 OCI 容器及其期望状态 |
| Eclipse KUKSA | 车辆数据层 | 以 VSS 模型提供车辆信号数据代理 |
| RAUC | 嵌入式 OTA | A/B 系统升级、签名和回滚 |

### 3.2 关键兼容性结论

`meta-leda` 当前主分支的 README 仍声明依赖 **Kirkstone** 系列层，而本项目计划使用 **Scarthgap**。因此不能把它直接加入 Scarthgap 的 `BBLAYERS` 并期待无修改构建成功。

建议采用以下顺序：

1. 在 Scarthgap 基线中直接使用 `meta-virtualization`、`meta-rauc`、`meta-openembedded`。
2. 检查 Eclipse Kanto 是否已有匹配 Scarthgap 的 `meta-kanto` 分支；没有则移植具体 recipes。
3. 从 `meta-leda` 参考 Kanto 自动部署清单、A/B 分区、预装 OCI 镜像、KUKSA 和遥测配置。
4. 不继承 Leda 的整套 distro 配置，避免与 BSP、`meta-ros` 和产品安全策略发生大范围冲突。
5. 将所有移植内容放入本项目自己的产品层，例如 `meta-my-autodrive`。

换句话说：**参考 Leda 的架构和 recipes，逐组件移植；不要在 Scarthgap 上生硬叠加 Kirkstone 版 meta-leda。**

## 4. 智驾项目评估

### 4.1 Autoware

**匹配度：高**

- ROS 2 原生，模块涵盖感知、定位、规划、控制、车辆接口和系统监控。
- 适合与 `meta-ros` 共用构建体系，也适合把重型算法节点容器化。
- 可借鉴 Open AD Kit/SOAFEE 的“Yocto 基础系统 + 容器化 Autoware”路线。
- EMOS 可负责自然语言任务、运营问答、事件解释、语义导航目标和人工确认。
- EMOS 不应替代 Autoware 的实时规划、轨迹跟踪、故障诊断和最小风险状态逻辑。

推荐边界：

```text
EMOS: “前往 3 号装卸区，途中避开封闭道路”
  -> 任务校验/权限检查
  -> Autoware Mission Planning API
  -> Autoware 行为规划、运动规划和控制
  -> 独立 Safety Supervisor 监督
```

### 4.2 F1TENTH / RoboRacer

**匹配度：高，适合首个 PoC**

- ROS 2、小型 Ackermann 底盘和仿真生态便于快速验证。
- 计算和传感器规模远小于完整 Autoware，适合先打通 Yocto、DDS、容器和 Web UI。
- 可用 Nav2/Kompass 或自定义赛道规划器构造确定性技能，再由 EMOS 编排。

### 4.3 Apollo

**匹配度：低**

- 主要依赖 Cyber RT、Bazel、CUDA 和其自身容器/工具链。
- 与 ROS 2/meta-ros 的构建收益有限，移植成本高。
- 如必须共存，建议把 Apollo 保持为独立容器或独立计算节点，通过网关暴露少量车辆状态和任务接口。

### 4.4 openpilot

**匹配度：低到中**

- 有独立的设备系统、消息总线和车型适配方式。
- 更适合研究量产车辆的纵横向辅助驾驶接口，而非作为 meta-ros 的主体包集合。
- 可以桥接 CAN/车辆状态，但不要为“统一技术栈”而重写其核心架构。

### 4.5 仿真项目

CARLA、AWSIM、Gazebo/ros_gz 适合作为开发机或 CI 中的仿真环境，通常不部署进车端最小 Yocto 镜像：

- AWSIM 优先验证 Autoware 场景。
- Gazebo/ros_gz 优先验证 Nav2、ros2_control、机械臂和传感器插件。
- CARLA 适合大规模自动驾驶场景和传感器仿真。

## 5. 具身智能项目评估

### 5.1 Nav2 + ros2_control

**匹配度：最高**

- Nav2 提供移动机器人导航行为树、规划、控制、恢复和地图能力。
- `ros2_control` 统一底盘、转向、关节和执行器接口。
- 两者适合原生编入 Yocto 镜像，构成 EMOS 可调用的确定性技能层。

### 5.2 Kompass

**匹配度：高**

Kompass 属于 EMOS 生态中的导航与运动能力，可用于移动机器人和低速平台。建议把它放在确定性技能层，而不是让 VLM 直接生成控制输出。

不推荐：

```text
VLM 看到障碍物 -> LLM 判断 -> 直接控制转向/制动
```

推荐：

```text
激光雷达/相机感知节点 -> 障碍物与可行驶空间
  -> Nav2/Kompass/Autoware 局部规划器
  -> 受约束控制器
  -> Safety Supervisor / 急停

VLM/EMOS -> 场景语义、任务意图、异常解释
  -> 选择已验证技能或请求人工确认
```

### 5.3 MoveIt 2

**匹配度：机械臂高，纯车辆低**

- 适合机械臂、移动操作机器人、自动充电/插拔、装卸和巡检作业。
- 普通轮式车辆的路径和轨迹规划优先使用 Autoware、Nav2 或 Kompass。
- 对“移动底盘 + 机械臂”，可由 EMOS 先调用导航技能，再调用 MoveIt 2 操作技能。

### 5.4 Open-RMF

**匹配度：多车/多机器人场景高**

- 用于车队任务分配、交通协调、门、电梯和基础设施适配。
- 更适合部署在站端、边缘服务器或数据中心，不必全部编入每台车的 Yocto 镜像。
- EMOS 负责人与车队的自然语言交互，Open-RMF 负责确定性调度和冲突协调。

### 5.5 LeRobot / OpenVLA

**匹配度：研究高，原生 Yocto 集成低**

- Python、PyTorch、Transformers、CUDA 和模型权重依赖较重。
- 推荐在 Jetson 容器、独立 GPU 节点或服务器中运行推理服务。
- 通过 ROS 2 Action/Service、gRPC 或 Zenoh 返回高层动作、目标位姿或技能参数。
- 模型生成的动作必须经过范围检查、碰撞检查、速度限制和安全控制器。

## 6. EMOS/EmbodiedAgents 部署方式

### 6.1 不推荐在目标机使用 apt

Yocto 镜像默认不是 Ubuntu/Debian，通常没有 apt 软件源。即使启用了 RPM/DEB/IPK 包管理，也不应在量产设备上临时安装未锁定依赖的软件。

三种可行方式：

| 方式 | 适用阶段 | 优点 | 缺点 |
|---|---|---|---|
| BitBake 原生 recipe | 稳定量产组件 | 可复现、可审计、与镜像一致 | Python/AI 依赖配方工作量大 |
| OCI 容器 | EMOS、Web UI、VLM、快速迭代应用 | 隔离、独立更新、开发效率高 | 需要容器运行时和资源治理 |
| 独立 AI 节点 | 大模型、GPU 栈与 BSP 冲突时 | 驱动自由度高、故障域清晰 | 增加网络、时延和系统复杂度 |

首个 PoC 推荐“混合部署”：

- 原生镜像：ROS 2 RMW、驱动、`ros2_control`、安全监控、车辆网关、RAUC。
- 容器：EMOS、EmbodiedAgents、Sugarcoat/Web UI、VLM/LLM 适配器。
- 可选 GPU 节点：大模型和高吞吐视觉模型。

### 6.2 Recipe 的准确含义

项目中有两类“配方”，必须避免混淆：

- **BitBake recipe (`.bb`)**：描述如何下载、交叉编译、打包和安装系统软件。
- **EMOS recipe（Python）**：描述 agent、组件、连接、启动和应用行为编排。

EMOS Python recipe 不应承载安全关键车辆控制算法。它应组合已经验证并具有超时、取消、权限和状态反馈的 ROS 2 技能。

示例职责：

```text
EMOS Recipe
  - 注册 Camera/Lidar/Audio 输入
  - 注册 VLM/LLM Agent
  - 注册 navigate_to、dock、inspect、stop 等白名单技能
  - 定义 Web UI 和遥测输出
  - 定义人工确认与失败回退

ROS 2 Skill Server
  - 检查目标和当前车辆状态
  - 调用 Autoware/Nav2/Kompass Action
  - 实施速度、区域、权限和超时约束
  - 向 Safety Supervisor 报告状态
```

## 7. 推荐系统架构

```mermaid
flowchart TB
    subgraph Cloud[云端 / 运维中心]
        OTA[OTA 制品与签名]
        Fleet[车队与遥测平台]
        Model[模型服务/模型仓库]
    end

    subgraph Vehicle[车端高性能计算平台]
        subgraph Base[Yocto 基础系统]
            BSP[BSP / Kernel / GPU / CAN / Ethernet]
            SEC[Secure Boot / TPM / dm-verity]
            RAUC[RAUC A/B OTA]
            CR[containerd + Kanto]
        end

        subgraph Native[原生确定性 ROS 2 域]
            DDS[DDS / ROS 2 Jazzy]
            Drivers[传感器与车辆驱动]
            Skills[Autoware / Nav2 / Kompass / ros2_control]
            Safety[Safety Supervisor / Watchdog / E-stop]
            Gateway[Vehicle/KUKSA Gateway]
        end

        subgraph Apps[容器化非安全关键域]
            EMOS[EMOS / EmbodiedAgents]
            VLM[VLM / LLM / ASR / TTS]
            UI[Sugarcoat / Web UI]
            Telemetry[日志与遥测代理]
        end
    end

    BSP --> Drivers
    DDS --> Drivers
    Drivers --> Skills
    Skills --> Safety
    Safety --> Drivers
    CR --> Apps
    EMOS -->|白名单 Action/Service| Skills
    Skills -->|状态与诊断| EMOS
    Gateway <--> Skills
    OTA --> RAUC
    Fleet <--> Telemetry
    Model --> VLM
    UI <--> EMOS
```

## 8. 分阶段实施路线

### Phase 0：最小构建基线

- 建立 `kas` 配置，固定 poky、meta-openembedded、meta-ros 和 BSP commit。
- 先构建 QEMU ARM64，再切换目标硬件。
- 产出最小镜像、SDK、许可证清单、SBOM 和可复现构建记录。
- 验证 systemd、网络、SSH、时间同步、存储和日志轮转。

### Phase 1：ROS 2 基础能力

- 加入 ROS 2 Jazzy core、RMW、diagnostics、lifecycle 和 rosbag2。
- 验证跨主机 DDS、QoS、发现范围和网络拥塞。
- 加入 CAN、摄像头、雷达/激光雷达和底盘驱动。
- 通过 `ros2_control` 或车辆接口统一执行器访问。

### Phase 2：确定性自主能力

- 低速小车：Nav2/Kompass。
- 道路车辆：Autoware Core，再逐步加入 Universe 组件。
- 移动操作：Nav2 + MoveIt 2。
- 建立仿真、回放、SIL/HIL 和故障注入测试。

### Phase 3：SDV 运维能力

- 集成 containerd/Kanto 或等价 OCI 管理方案。
- 集成 RAUC A/B、签名、回滚和断电恢复测试。
- 评估 KUKSA.val/VSS 作为车身信号抽象层。
- 接入 OpenTelemetry、日志、指标和远程诊断。

### Phase 4：EMOS 上层智能

- 容器化部署 EMOS/EmbodiedAgents 和 UI。
- 为底层能力封装有状态、可取消、有超时的 ROS 2 Actions。
- 建立技能白名单、权限、速度/区域限制、人工确认和审计日志。
- 先实现“查询、解释、任务下发”，最后再开放有限的自主任务组合。

### Phase 5：量产加固

- 进程/容器资源配额、只读文件系统、最小权限和 seccomp/AppArmor。
- 安全启动、密钥管理、镜像签名、SBOM、CVE 扫描和许可证合规。
- 明确 QM 与安全相关域的边界；对 ISO 26262、ISO 21434、UNECE R155/R156 进行项目级分析。
- 对 AI 输出执行确定性校验，并保证断网、模型超时和幻觉不会破坏基础驾驶能力。

## 9. 建议的仓库结构

```text
my-meta-ros/
├── kas/
│   ├── base.yml
│   ├── qemuarm64.yml
│   └── jetson-orin.yml
├── meta-my-autodrive/
│   ├── conf/
│   ├── recipes-core/images/
│   ├── recipes-ros/
│   ├── recipes-containers/
│   ├── recipes-ota/
│   └── recipes-security/
├── containers/
│   ├── emos/
│   ├── web-ui/
│   └── model-adapter/
├── ros_ws/
│   └── src/
│       ├── vehicle_gateway/
│       ├── skill_server/
│       └── safety_supervisor/
├── emos/
│   └── recipes/
├── tests/
│   ├── qemu/
│   ├── hil/
│   └── security/
└── docs/
```

## 10. 第一阶段建议验收项

第一阶段不要以“完整 Autoware + EMOS 已启动”为目标，而应以以下可测结果为目标：

1. `kas build` 可从干净环境生成目标镜像。
2. 设备启动后 ROS 2 Jazzy publisher/subscriber 和跨机 DDS 正常。
3. 一个模拟或真实底盘能通过受约束 ROS 2 Action 执行 `navigate_to` 和 `stop`。
4. EMOS 容器能调用该 Action，但无法直接访问 CAN 和执行器设备节点。
5. Web UI 能展示任务状态、车辆状态和安全监控状态。
6. RAUC 能完成签名 A/B 升级、失败回滚和断电恢复。

## 11. 上游参考

- Yocto Project releases: <https://wiki.yoctoproject.org/wiki/Releases>
- meta-ros: <https://github.com/ros/meta-ros>
- OE4T meta-tegra: <https://github.com/OE4T/meta-tegra>
- Eclipse Leda: <https://eclipse-leda.github.io/leda/>
- meta-leda: <https://github.com/eclipse-leda/meta-leda>
- Eclipse Kanto: <https://eclipse.dev/kanto/>
- Eclipse KUKSA: <https://eclipse-kuksa.github.io/kuksa-website/>
- RAUC: <https://github.com/rauc/rauc>
- EMOS: <https://github.com/automatika-robotics/emos>
- EmbodiedAgents: <https://github.com/automatika-robotics/embodied-agents>
- Kompass: <https://github.com/automatika-robotics/kompass>
- Autoware: <https://github.com/autowarefoundation/autoware>
- Open AD Kit: <https://autowarefoundation.github.io/openadkit-docs/>
- Navigation2: <https://github.com/ros-navigation/navigation2>
- ros2_control: <https://github.com/ros-controls/ros2_control>
- MoveIt 2: <https://github.com/moveit/moveit2>
- Open-RMF: <https://github.com/open-rmf/rmf>
- LeRobot: <https://github.com/huggingface/lerobot>
- OpenVLA: <https://github.com/openvla/openvla>
- F1TENTH: <https://f1tenth.org/>
- Apollo: <https://github.com/ApolloAuto/apollo>
- openpilot: <https://github.com/commaai/openpilot>
