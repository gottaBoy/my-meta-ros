# AI 原生 SDV 功能模块与 AUTOSAR 能力映射

## 1. 文档目标

本文把项目的 37 个功能模块与 AUTOSAR Adaptive Platform、Classic Platform 的相关能力建立**功能映射关系**，用于：

- 检查车端平台能力是否完整；
- 明确 ROS 2、Yocto、容器和 AUTOSAR 之间的边界；
- 指导 L2 数采、L4 智驾和具身智能模块逐步实现；
- 为未来接入商业 AUTOSAR Adaptive 栈或 Classic ECU 保留替换点；
- 避免把 Autoware、EMOS、云平台等应用错误地当成 AUTOSAR 功能簇。

基准版本为 **AUTOSAR R25-11**。本映射不表示接口等价、行为等价、过程合规或产品认证，项目保持 **AUTOSAR-aligned，而非 AUTOSAR-compliant**。

机器可读映射位于：

- `config/sdv-capability-domains.yaml`：项目自身能力模型；
- `config/autosar-module-mapping.yaml`：AUTOSAR 对标、差距和替换策略；
- `scripts/check-autosar-mapping.py`：映射完整性检查。

## 2. 模块前缀

这些前缀是项目内部编号，不是 AUTOSAR 官方缩写。

| 前缀 | 英文 | 含义 | 典型内容 |
|---|---|---|---|
| `CLD` | Cloud | 云端与工程平台域 | OTA 车队、数据平台、AI 生命周期、合规证据 |
| `CON` | Connectivity | 连接与通信域 | CAN/Ethernet、ROS 2/DDS、SOME/IP、诊断、云连接 |
| `CMP` | Compute | 计算平台域 | BSP、Yocto OS、执行、更新、健康、安全、容器和 AI 运行时 |
| `CTL` | Control | 控制与行为域 | 模式、指令仲裁、安全监督、智驾、最小风险和具身技能 |

例如 `CMP-PLATFORM-HEALTH` 表示“Compute 域的平台健康管理能力”。它可参考 Adaptive Platform 的 Platform Health Management，但开源实现并不因此成为 AUTOSAR 实现。

## 3. 映射关系类型

| 类型 | 含义 | 实施原则 |
|---|---|---|
| `direct-capability` | 存在接近的 Adaptive 平台能力 | 先实现稳定项目 API，未来允许替换为合格 AUTOSAR 服务 |
| `adapter-required` | 功能重叠但协议、数据或生命周期语义不同 | 设置显式网关，不让业务应用直接承担协议转换 |
| `adaptive-application` | 运行在 Adaptive 风格平台之上的应用 | 使用平台服务，但不宣称其属于 AUTOSAR Functional Cluster |
| `classic-safety-island` | 主要落在安全 MCU 或 Classic ECU | Linux HPC 只提供受约束意图，最终安全仲裁留在安全岛 |
| `outside-autosar` | 云端、工程、数据和 AI 生命周期扩展 | 保持标准中立，通过制品、诊断、更新和通信接口连接车端 |

## 4. AI 时代能力模型

AUTOSAR 主要提供车端平台标准化基线。本项目在其外部增加数据闭环、模型运行保障和具身 Agent 治理：

```mermaid
flowchart TB
    subgraph AI[AI 原生增强层]
        Data[数据飞轮<br/>采集、治理、回灌、仿真]
        Model[模型生命周期<br/>训练、签名、评测、发布、回滚]
        Runtime[AI Runtime Assurance<br/>资源、时限、OOD、降级]
        Agent[Agent Governance<br/>白名单技能、权限、审计、人类确认]
    end

    subgraph Apps[智驾与具身应用层]
        AD[Autoware / 自研智驾]
        Skills[Nav2 / MoveIt 2 / Kompass Skills]
        EMOS[EMOS / EmbodiedAgents]
    end

    subgraph Adaptive[Adaptive-aligned 车端平台基线]
        EM[Execution / State]
        PHM[Health / Diagnostics / Log]
        UCM[Update / Persistency]
        COM[Communication / Time / Network]
        SEC[Crypto / Identity and Access]
    end

    subgraph Classic[Classic 或等效安全岛]
        MCU[Safety MCU]
        BSW[EcuM / BswM / WdgM / E2E / SecOC]
        Act[线控底盘与执行器]
    end

    Data --> Model --> Runtime
    Runtime --> AD
    Runtime --> Skills
    Agent --> EMOS --> Skills
    AD --> Adaptive
    Skills --> Adaptive
    Adaptive -->|受约束命令与 E2E 状态| MCU --> BSW --> Act
```

核心规则：

1. AUTOSAR 是车规平台能力基线，不是完整的 AI 汽车架构。
2. ROS 2/DDS 不等于 `ara::com`，跨边界必须通过类型、QoS、版本和权限受控的 Adapter。
3. VLM、LLM 和 Agent 不能直接写转向、制动、电机或底盘原始命令。
4. AI 模型必须像软件一样具备身份、签名、版本、兼容性、健康状态和回滚策略。
5. 安全关键控制必须有独立监督、超时、E2E 保护和最小风险行为。

## 5. Cloud 模块映射

Cloud 域主要是 AUTOSAR 车端标准之外的工程与 AI 闭环能力，但需要消费或生成 AUTOSAR 兼容制品与车端状态。

| 模块 | 主要功能 | AUTOSAR 关联 | 关系 | AI/智驾增强与实现重点 |
|---|---|---|---|---|
| `CLD-DEVSECOPS` | 多版本、多 BSP 构建，签名、SBOM、来源与发布门禁 | AUTOSAR Methodology、ARXML 工件 | 车外扩展 | 同时管理代码、系统镜像、容器、模型、地图和标定的可追溯发布 |
| `CLD-ARTIFACT-REGISTRY` | 保存不可变系统、OCI、模型、地图和标定制品 | UCM 的车端消费侧 | 车外扩展 | 统一 digest、兼容矩阵、保留策略和制品签名 |
| `CLD-OTA-FLEET` | 车队清单、分组、灰度、暂停、召回和结果审计 | Adaptive UCM | 车外扩展 | OTA 不只更新 OS，还协调应用、模型、地图与配置版本 |
| `CLD-DATA-PLATFORM` | 数据目录、上传、质量、留存和权限 | Persistency 仅覆盖车端局部状态 | 车外扩展 | 建立 L2 数采到训练、回灌和验证的数据飞轮 |
| `CLD-FLEET-OBSERVABILITY` | 汇聚车队日志、指标、Trace、DTC 和健康状态 | Log and Trace、Diagnostics、PHM、Classic Dem | 车外扩展 | 关联软件、模型、场景和故障，支持 AI 退化分析 |
| `CLD-SCENARIO-DIGITAL-TWIN` | 场景库、SIL/HIL、回放、覆盖率和残余风险 | 无直接 Functional Cluster | 车外扩展 | 使用 OpenSCENARIO/OpenDRIVE/rosbag2 建立闭环验证 |
| `CLD-AI-LIFECYCLE` | 数据集与模型注册、评测、签名、晋级、监控和回滚 | UCM、Cryptography 提供部分车端基础 | 车外扩展 | 增加模型卡、OOD、漂移、场景覆盖和模型供应链治理 |
| `CLD-COMPLIANCE-EVIDENCE` | 管理需求、测试、风险、软件、模型和发布证据 | AUTOSAR 工件只是证据输入之一 | 车外扩展 | 统一关联国标、功能安全、SOTIF、网络安全和 AI 证据 |

## 6. Connectivity 模块映射

| 模块 | 主要功能 | Adaptive Platform | Classic Platform | 关系与实现重点 |
|---|---|---|---|---|
| `CON-TIME-SYNC` | PTP/gPTP/GNSS PPS、时钟质量、holdover 和故障上报 | Time Synchronization | StbM、CanTSyn、EthTSyn | 平台基线近似；额外定义传感器时间质量和回放语义 |
| `CON-INVEH-NETWORK` | CAN FD、以太网、VLAN、TSN、QoS 和分区 | Communication Management、Network Management | ComM、Nm、CanSM、EthSM、COM、PduR、CanIf、EthIf | 需要适配；Linux 网络状态不能直接替代 ECU/网络状态管理 |
| `CON-ROS2-DDS` | ROS 2 RMW、DDS QoS、安全、发现和零拷贝 | Communication Management / `ara::com` | 无直接等价 | 需要适配；冻结 IDL、QoS、版本和错误语义 |
| `CON-SERVICE-GATEWAY` | SOME/IP、DDS、ROS 2 服务互通与权限控制 | Communication Management、IAM | SoAd、TcpIp、PduR | 需要适配；由生成式 Facade 统一处理版本和类型转换 |
| `CON-VEHICLE-DATA-BROKER` | VSS/KUKSA 信号模型、质量、权限和订阅 | Communication、Persistency、IAM | COM、PduR | 需要适配；保留独立语义数据层，不等同于 AUTOSAR 信号栈 |
| `CON-CLOUD-GATEWAY` | mTLS、离线缓存、流量策略和证书管理 | Communication、Network、Crypto、IAM | 无直接等价 | 需要适配；云协议插件与车内数据模型解耦 |
| `CON-DIAGNOSTICS` | UDS、DoIP、SOVD、DTC、库存和受控服务访问 | Diagnostics | Dcm、Dem、DoIP | 平台基线近似；扩展 AI 模型健康、传感器质量和数据故障模型 |
| `CON-V2X` | V2X 消息、信任、协同感知和时延质量 | Communication、Crypto、Time | SecOC | 上层应用；协同感知置信度与融合逻辑属于智驾应用 |

## 7. Compute 模块映射

`CMP` 表示项目内部的 **Compute 计算平台域**。

| 模块 | 主要功能 | Adaptive Platform | Classic Platform | 关系与实现重点 |
|---|---|---|---|---|
| `CMP-BSP-HAL` | Bootloader、Kernel、驱动、设备树、GPU/NPU/Camera/HSM | OS Interface、Hardware Acceleration Interface | MCAL、EcuAb | 平台基线近似；把 Jetson/Qualcomm 特有依赖封装在 BSP/HAL |
| `CMP-YOCTO-OS` | 可复现 Linux 镜像、只读根、SDK、SBOM 和安全策略 | OS Interface、Execution Management | OS、EcuM | 平台基线近似；Yocto 镜像本身不等于 Adaptive Platform |
| `CMP-EXECUTION-MANAGER` | 服务启动、依赖、重启、deadline 和状态报告 | Execution Management | EcuM、BswM、SchM | 平台基线近似；在 systemd 上增加声明式执行清单和统一状态 API |
| `CMP-UPDATE-MANAGER` | 系统、应用、模型、地图与配置的验证、安装、激活和回滚 | Update and Configuration Management | 通常由项目或供应商方案承载 | 平台基线近似；RAUC/OCI 之上增加跨制品兼容性事务 |
| `CMP-PLATFORM-HEALTH` | alive/deadline/logical/resource 监督、隔离、降级与恢复 | Platform Health Management | WdgM、Dem | 平台基线近似；增加 GPU/NPU、模型 OOD 和传感器质量监督 |
| `CMP-IDENTITY-CRYPTO` | 设备与工作负载身份、授权、密钥、证书、签名与证明 | Cryptography、Identity and Access Management | Csm、Crypto、KeyM | 平台基线近似；扩展模型来源、容器身份与细粒度技能授权 |
| `CMP-CONTAINER-RUNTIME` | OCI 生命周期、desired state、资源/设备限制和回滚 | Container Management、Execution Management、UCM | 无直接等价 | 平台基线近似；容器不能承载最终硬实时和安全关键执行器闭环 |
| `CMP-RESOURCE-MANAGER` | CPU/GPU/NPU/内存/IO/热设计预算和混合关键性隔离 | Execution Management、PHM | WdgM 的部分监督能力 | 需要适配；增加 AI 资源预算、抢占、热降级和性能确定性 |
| `CMP-ACCELERATOR-RUNTIME` | TensorRT/QNN/ONNX Runtime 后端和硬件能力发现 | Hardware Acceleration Interface、PHM | 无直接等价 | 上层 AI 平台扩展；提供后端中立推理 Provider API |
| `CMP-MODEL-RUNTIME-API` | 签名模型加载、版本、兼容性、deadline、OOD 和 fallback | Crypto、Persistency、PHM、UCM | 无直接等价 | 上层 AI 平台扩展；模型成为一等可管理运行单元 |
| `CMP-PERSISTENCY` | 版本化状态、事务恢复、迁移、磨损与保护存储 | Persistency | NvM、MemIf | 平台基线近似；批量传感器数据和模型缓存使用独立受限存储 |
| `CMP-LOCAL-OBSERVABILITY` | 本地日志、指标、Trace、Crash、启动原因和留存策略 | Log and Trace、PHM、Diagnostics | Dem | 平台基线近似；增加 ROS 分布式 Trace 和推理关联 ID |

## 8. Control 模块映射

| 模块 | 主要功能 | Adaptive Platform | Classic Platform / 安全岛 | 关系与实现重点 |
|---|---|---|---|---|
| `CTL-SAFETY-MCU-ADAPTER` | HPC 与安全 MCU 间命令、状态、E2E 和看门狗握手 | Communication、PHM | EcuM、BswM、COM、PduR、E2E、SecOC、WdgM | 安全岛；保持接口小、确定、可生成、可故障注入 |
| `CTL-VEHICLE-GATEWAY` | Linux 访问底盘和线控的唯一入口，执行范围、协议和故障校验 | Communication、Diagnostics、IAM | COM、PduR、Dcm、Dem、E2E、SecOC | 需要适配；业务节点禁止直接访问 CAN 或执行器 |
| `CTL-MODE-MANAGER` | startup/standby/manual/autonomous/degraded/shutdown 状态机 | State Management、Execution Management | EcuM、BswM、ComM | 平台基线近似；增加 ODD、远控责任和 Agent 权限状态 |
| `CTL-COMMAND-ARBITER` | 人驾、远控、智驾和 Agent 指令的权限、优先级、有效期与拒绝 | State Management、IAM | BswM、E2E、SecOC、WdgM | 安全岛；HPC 做策略，MCU 保留最终确定性仲裁 |
| `CTL-SAFETY-SUPERVISOR` | 独立监控、故障隔离、降级和安全 MCU 协同 | PHM、State Management | WdgM、Dem、EcuM、BswM、E2E | 安全岛；实现由 HARA 和技术安全概念驱动 |
| `CTL-AUTONOMY-STACK` | 感知、预测、规划、控制与定位 | Communication、Execution、PHM、Time 提供平台服务 | E2E、WdgM 保护边界 | Adaptive 应用；Autoware 不是 AUTOSAR Functional Cluster |
| `CTL-MINIMAL-RISK-MANEUVER` | 故障或 ODD 退出时的降级轨迹、停车和紧急行为 | State Management、PHM | BswM、WdgM、Dem、E2E | 安全岛；HPC 可生成丰富策略，MCU 必须保留独立可执行 fallback |
| `CTL-ROBOT-SKILLS` | 导航、泊车、机械臂等有类型、可取消、可补偿技能 | Communication、Execution、PHM | 通常无直接映射 | Adaptive 应用；使用 ROS 2 Action 封装 Nav2/MoveIt 2/Kompass |
| `CTL-AGENT-GATEWAY` | Agent 白名单、参数校验、授权、人类确认、审计和 fallback | IAM、Communication、Log and Trace | 不允许直接进入执行器 BSW | Adaptive 应用；EMOS/LLM 只能调用受约束技能 |

## 9. 三种实现和替换模式

### 9.1 开源原生模式

适用于 QEMU、Raspberry Pi、原型车和早期 Jetson 验证：

- Yocto/OpenEmbedded + systemd 提供 OS 与生命周期；
- ROS 2/DDS 提供应用通信；
- RAUC/OSTree、containerd/Kanto 提供更新和应用部署；
- KUKSA/VSS 提供车辆数据抽象；
- Linux PTP、TPM2、journald/DLT、ROS diagnostics 提供基础平台能力；
- Safety MCU 使用安全 RTOS 或独立固件，但不宣称 AUTOSAR 合规。

此模式实现的是项目 API 和能力，不使用 AUTOSAR 商标做产品合规声明。

### 9.2 AUTOSAR Adapter 模式

适用于 Linux HPC 与已有 AUTOSAR ECU 共存：

- `CON-SERVICE-GATEWAY` 处理 `ara::com`/SOME-IP 与 DDS/ROS 2 的类型和生命周期转换；
- `CTL-SAFETY-MCU-ADAPTER` 处理 E2E、SecOC、心跳和最终安全状态；
- `CON-DIAGNOSTICS` 统一 UDS/DoIP/SOVD 与 AI 原生健康事件；
- `CTL-MODE-MANAGER` 同步 Adaptive State Management 与 Classic EcuM/BswM 状态；
- 云端和 AI 生命周期保持独立，不绑定单一 AUTOSAR 供应商。

这是推荐的中期量产演进路线。

### 9.3 商业 Adaptive 栈替换模式

适用于需要供应商支持、标准接口或合规评估的量产域控：

- 使用商业或经过项目评估的 Adaptive Platform 服务替换执行、状态、健康、通信、更新、持久化、诊断、安全和日志实现；
- 保留项目定义的 Vehicle Data、Model Runtime、Autonomy、Robot Skills 和 Agent Gateway API；
- 通过 Contract Test 验证开源实现和商业实现的行为差异；
- 构建、数据、AI、云端和合规证据平台不随车端供应商整体替换。

## 10. 每个模块的实现合同

后续实现任一模块时，至少补齐以下内容：

| 合同项 | 必须回答的问题 |
|---|---|
| Responsibility | 模块唯一负责什么，明确不负责什么 |
| API/Data | 输入输出、数据类型、单位、坐标系、时间基准和版本是什么 |
| Lifecycle | 启动、运行、暂停、降级、恢复、关闭状态如何转换 |
| Timing | 周期、deadline、超时、最大抖动和过载策略是什么 |
| Health | alive、logical、deadline、resource 和依赖健康如何判断 |
| Safety | ASIL/QM 假设、安全状态、独立监督和 MRM 关系是什么 |
| Security | 身份、权限、密钥、数据边界、审计和滥用防护是什么 |
| Update | 更新单元、依赖、兼容性、激活条件和回滚是什么 |
| Observability | 日志、指标、Trace、DTC、事件 ID 和留存规则是什么 |
| Verification | 单测、集成、SIL/HIL、故障注入、性能和证据要求是什么 |
| AUTOSAR Boundary | 是直接参考、需要 Adapter、上层应用、安全岛还是车外扩展 |

建议为每个模块建立：

```text
requirements/<module-id>.yaml
interfaces/<module-id>/
tests/<module-id>/
compliance/evidence/<release-id>/<module-id>/
```

## 11. 推荐实施顺序

### P0：可启动、可诊断、可恢复的平台底座

1. `CMP-YOCTO-OS`、`CMP-BSP-HAL`；
2. `CMP-EXECUTION-MANAGER`、`CTL-MODE-MANAGER`；
3. `CMP-PLATFORM-HEALTH`、`CMP-LOCAL-OBSERVABILITY`；
4. `CMP-IDENTITY-CRYPTO`、`CON-DIAGNOSTICS`；
5. `CMP-PERSISTENCY`、`CMP-UPDATE-MANAGER`；
6. `CON-TIME-SYNC`、`CON-ROS2-DDS`。

最小 Demo 应证明：服务能受控启动，状态可观测，故障能触发降级，软件可签名更新并回滚。

### P1：L2 数采与数据闭环

1. `CON-INVEH-NETWORK`、`CON-VEHICLE-DATA-BROKER`；
2. `CON-CLOUD-GATEWAY`、`CLD-DATA-PLATFORM`；
3. `CLD-FLEET-OBSERVABILITY`、`CLD-OTA-FLEET`；
4. 建立时间质量、数据质量、隐私脱敏、断点续传和录制证据。

### P2：L4 控制安全链

1. `CTL-SAFETY-MCU-ADAPTER`、`CTL-VEHICLE-GATEWAY`；
2. `CTL-COMMAND-ARBITER`、`CTL-SAFETY-SUPERVISOR`；
3. `CTL-MINIMAL-RISK-MANEUVER`；
4. 最后接入 `CTL-AUTONOMY-STACK`；
5. 使用 SIL/HIL 和故障注入验证所有超时、断链、重启和降级路径。

### P3：AI 与具身智能增强

1. `CMP-RESOURCE-MANAGER`、`CMP-ACCELERATOR-RUNTIME`；
2. `CMP-MODEL-RUNTIME-API`、`CLD-AI-LIFECYCLE`；
3. `CTL-ROBOT-SKILLS`；
4. 最后接入 `CTL-AGENT-GATEWAY` 和 EMOS/EmbodiedAgents；
5. Agent 只调用有 schema、权限、timeout、cancel 和审计的技能。

## 12. 当前最小落地范围

在 WSL2 最多使用 40 GiB 的约束下，不同时构建多个 BSP 和 ROS 发行版。第一阶段只做：

```text
Scarthgap + qemuarm64 + base image
        + execution/mode state
        + health/diagnostics/logging
        + mock vehicle data
        + signed update manifest simulation
```

第一阶段不下载 Autoware 大仓库、不构建 Jetson BSP、不拉取大型 VLM 权重，也不运行多版本 Yocto 全矩阵。功能合同和 Adapter 可先在宿主机单测，完整镜像构建放到具备独立磁盘的 Linux 构建机或 CI。

## 13. 校验命令

```bash
./scripts/check-sdv-capabilities.py
./scripts/check-autosar-mapping.py
./scripts/check-compliance.py
```

新增模块时，前两个检查必须同时通过；否则表示模块没有产品归属、功能责任或 AUTOSAR/AI 能力定位。

## 14. 官方参考

- AUTOSAR Standards：<https://www.autosar.org/standards>
- AUTOSAR Adaptive Platform：<https://www.autosar.org/standards/adaptive-platform>
- AUTOSAR Classic Platform：<https://www.autosar.org/standards/classic-platform>
- AUTOSAR R25-11 Release Event：<https://www.autosar.org/news-events/details/autosar-release-event-r25-11>
- Eclipse S-CORE：<https://eclipse-score.github.io/score/main/>

