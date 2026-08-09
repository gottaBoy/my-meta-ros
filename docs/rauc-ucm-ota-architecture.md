# RAUC/UCM 车端 OTA 架构与实施方案

## 1. 一句话理解

RAUC/UCM 不是一个软件，而是上下两层能力的组合：

- **UCM（Update and Configuration Management）**：车端更新“大脑”，负责决定更不更、何时更、按什么顺序更、失败怎么办。
- **RAUC（Robust Auto-Update Controller）**：系统镜像更新“执行器”，负责把签名镜像可靠写入 A/B 分区，并与 Bootloader 协作完成启动确认和回退。

AUTOSAR Adaptive 将 UCM 定义为安全安装、更新、删除软件并维护软件记录的功能集群，并区分整车级 UCM Master 与本机/域级 UCM Subordinate。当前项目只做能力对标，不声明已经实现或符合完整 AUTOSAR UCM。

核心关系：

```text
hawkBit：发布给哪辆车
UCM：这辆车现在能否升级，以及怎样升级
RAUC：怎样安全更新 Linux A/B 系统
Bootloader：下一次启动哪个系统，失败时怎样退回
Health Supervisor：新系统是否真的可用
```

## 2. 架构关系

当前 L2 数采服务和 L4 智驾服务都通过 Docker 启动。这里的 RAUC/UCM 架构因此采用双通道：RAUC 更新 Yocto/BSP/Kernel/驱动/容器运行时和 Native 恢复底座，OCI Installer 更新 L2/L4 业务容器。核心 UCM、RAUC、Boot Confirm 和 Safety/Health 恢复链不能只放在 Docker 中。详细分阶段实施见 `docs/ota-staged-implementation-plan.md`。

```mermaid
flowchart TB
    Cloud[hawkBit<br/>Campaign与灰度发布]

    DDI[DDI Adapter<br/>mTLS与状态回传]
    UCM[Vehicle Update Manager<br/>UCM Facade]
    Policy[车辆条件与更新策略<br/>驻车/电量/温度/Consent]
    Journal[事务日志<br/>Action Journal]
    Outbox[Feedback与Evidence Outbox]
    Health[独立健康监督<br/>首启确认/Soak/PHM]

    RAUC[RAUC System Installer<br/>Rootfs A/B]
    OCI[OCI Installer<br/>容器应用]
    Content[Content Installer<br/>模型/地图/标定]
    MCU[ECU Updater<br/>UDS/DoIP/AURIX]

    Boot[Bootloader<br/>U-Boot/UEFI/Custom]
    SlotA[Rootfs A]
    SlotB[Rootfs B]
    Data[Persistent Data]

    Cloud --> DDI
    DDI --> UCM
    UCM --> Policy
    UCM --> Journal
    UCM --> RAUC
    UCM --> OCI
    UCM --> Content
    UCM --> MCU
    UCM --> Outbox

    RAUC --> Boot
    RAUC --> SlotA
    RAUC --> SlotB
    SlotA --> Data
    SlotB --> Data

    Health --> UCM
    Health --> RAUC
    Outbox --> DDI
```

图中不存在“云端直接安装”或“RAUC 自己决定升级”的路径。所有更新必须经过 UCM Facade 的验证、前置条件、事务和健康确认。

## 3. 职责边界

| 能力 | hawkBit | UCM Facade | RAUC |
|---|---|---|---|
| Target、Campaign、灰度 | 负责 | 消费发布任务 | 不负责 |
| 暂停、取消、失败阈值 | 负责云端策略 | 转换为车端动作 | 不负责 |
| 判断车辆是否允许升级 | 不负责 | 负责 | 不负责 |
| 驻车、电量、温度和 Consent | 不负责车端实现 | 负责 | 不负责 |
| Unified Release Manifest | 保存和分发 | 验证与执行 | 只处理 RAUC Bundle |
| 多组件依赖和顺序 | 表达能力有限 | 负责 | 只处理系统 Slot |
| Rootfs A/B 安装 | 不负责 | 调用 RAUC | 负责 |
| Bootloader Slot 协作 | 不负责 | 跟踪事务 | 负责适配 |
| 新系统首启功能确认 | 不负责 | 负责协调 | 提供 mark-good/mark-bad |
| OCI、模型、地图、标定 | Campaign 表达 | 调用对应 Manager | 不负责 |
| MCU/ECU 刷写 | Campaign 表达 | 调用 ECU Updater | 不负责 |
| 断电恢复和幂等 | 不负责车端事务 | 负责 | 负责安装局部恢复 |
| 最终证据与状态回传 | 接收和展示 | 汇总并持久补报 | 提供 Slot 和安装结果 |

RAUC 不能替代 UCM，因为 RAUC 不知道整车模式、驾驶员确认、Safety MCU、OCI 应用、AI 模型或跨 ECU 依赖。UCM 也不应自己实现块设备写入和 Bootloader 细节，而应委托 RAUC 等安装器。

## 4. UCM Facade 具体做什么

在当前项目中，不需要一开始完整实现商业 AUTOSAR UCM，可以让 `aura-ota-agent` 演进成 UCM Facade，对齐其能力模型。

建议核心接口：

```text
GetInventory()
ReceiveCampaign()
ValidateRelease()
PrepareUpdate()
InstallComponent()
ActivateRelease()
ConfirmRelease()
RollbackRelease()
CancelUpdate()
ReportEvidence()
```

UCM 自己不直接操作分区、Docker Socket 或 CAN，而是调用受控执行器：

| 制品类型 | UCM 调用的执行器 |
|---|---|
| Yocto Rootfs、Kernel、DTB | RAUC System Installer |
| ROS 2、EMOS 应用容器 | OCI Installer |
| AI 模型 | Model Manager |
| 地图、标定、配置 | Content Manager |
| Safety MCU、传感器 ECU | UDS/DoIP/AURIX Updater |
| OTA Agent 自身 | RAUC 或独立 Supervisor |

建议内部模块：

```text
aura-ota-agent / Vehicle Update Manager
  ├── HawkBitDDIAdapter
  ├── ReleaseVerifier
  ├── ConditionProvider
  ├── ActionJournal
  ├── InstallerCoordinator
  ├── RaucInstallerAdapter
  ├── OCIInstallerAdapter
  ├── ContentInstallerAdapter
  ├── MCUInstallerAdapter
  ├── HealthSupervisorClient
  ├── FeedbackOutbox
  └── EvidenceReporter
```

初期可以保持单进程，但接口、状态所有权和权限边界应按上述模块设计。

## 5. UCM 更新状态机

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> RECEIVED: receive action
    RECEIVED --> VALIDATING: load manifest
    VALIDATING --> PRECONDITION_CHECK: trust and compatibility pass
    PRECONDITION_CHECK --> DOWNLOADING: vehicle permits update
    DOWNLOADING --> VERIFIED: artifacts downloaded
    VERIFIED --> INSTALLING: signature and digest pass
    INSTALLING --> STAGED: inactive targets prepared
    STAGED --> REBOOT_PENDING: system activation required
    STAGED --> CONFIRMING: no reboot required
    REBOOT_PENDING --> BOOT_CONFIRMING: resume after reboot
    BOOT_CONFIRMING --> CONFIRMING: expected slot active
    CONFIRMING --> COMMITTED: independent health pass
    COMMITTED --> REPORTED: final feedback acknowledged
    REPORTED --> IDLE

    VALIDATING --> FAILED: release rejected
    PRECONDITION_CHECK --> DEFERRED: unsafe vehicle state
    DOWNLOADING --> FAILED: download failed
    VERIFIED --> FAILED: verification failed
    INSTALLING --> ROLLING_BACK: install failed
    BOOT_CONFIRMING --> ROLLING_BACK: boot fallback
    CONFIRMING --> ROLLING_BACK: health failed
    ROLLING_BACK --> ROLLED_BACK: recovery completed
    ROLLED_BACK --> FAILED
    DEFERRED --> PRECONDITION_CHECK: retry window
    FAILED --> REPORTED
```

关键原则：

> hawkBit 的 `closed/success` 只能在 `COMMITTED` 后发送，不能在镜像写完或准备重启时发送。

每次状态变化必须先持久化，再执行外部副作用或发送反馈。Action Journal 至少保存：

```text
action_id
release_id
manifest_digest
current_phase
target_components
expected_slot
observed_slot
previous_versions
target_versions
precondition_snapshot
verification_evidence
failure_code
rollback_plan
feedback_sequence
created_at / updated_at
```

建议使用 SQLite WAL 或经过掉电测试的 append-only journal。现有镜像历史文件不能替代完整更新事务。

## 6. RAUC 具体怎样工作

典型存储布局：

```text
Bootloader / Boot State
Rootfs A
Rootfs B
Persistent Data
Recovery（可选）
```

车辆当前从 Slot A 启动时：

1. UCM 收到 hawkBit Action；
2. 校验 Unified Release Manifest 的 schema、签名、有效期和适用范围；
3. 检查车型、硬件、Bootloader、当前版本和组件依赖；
4. 检查驻车、电源、温度、磁盘、网络和驾驶员确认；
5. 下载签名的 `.raucb` Bundle；
6. RAUC 验证 Bundle 签名和 `compatible`；
7. RAUC 识别当前 Slot A；
8. RAUC 将新系统写入非活动 Slot B；
9. RAUC/Bootloader 将 B 设置为下一启动目标；
10. UCM 持久化 `REBOOT_PENDING`，向 hawkBit 报告 `proceeding/rebooting`；
11. 车辆重启进入 B；
12. UCM 从 Action Journal 恢复未完成事务并确认实际 Slot；
13. 独立 Health Supervisor 检查 systemd、ROS 2、传感器、容器和 Safety MCU；
14. 健康通过后执行 `rauc status mark-good`；
15. UCM 进入 `COMMITTED`，再向 hawkBit 发送 `closed/success`；
16. 如果 B 未启动或健康失败，Bootloader/RAUC 回退到 A，UCM 上报 rollback/failure。

禁止的错误流程：

```text
镜像写入完成 -> closed/success -> reboot
```

正确流程：

```text
镜像写入完成 -> proceeding/rebooting -> reboot
-> 新 Slot 首启 -> 独立健康确认 -> mark-good
-> closed/success
```

## 7. 系统更新时序

```mermaid
sequenceDiagram
    participant HawkBit as Eclipse hawkBit
    participant DDI as DDI Adapter
    participant UCM as UCM Facade
    participant Policy as Condition Provider
    participant RAUC
    participant Boot as Bootloader
    participant Health as Health Supervisor
    participant Outbox as Feedback Outbox

    HawkBit->>DDI: deployment assignment
    DDI->>UCM: action and signed release manifest
    UCM->>UCM: persist RECEIVED
    UCM->>UCM: verify schema, signature and compatibility
    UCM->>Policy: request update permission
    Policy-->>UCM: parked, power, thermal and consent result
    UCM->>RAUC: install bundle into inactive slot
    RAUC-->>UCM: target slot prepared
    UCM->>UCM: persist REBOOT_PENDING
    UCM->>Outbox: proceeding / rebooting
    Outbox->>DDI: durable intermediate feedback
    UCM->>Boot: controlled reboot
    Boot->>Boot: boot target slot or fallback
    Boot-->>UCM: agent restarts
    UCM->>UCM: resume action from journal
    UCM->>Health: verify OS, ROS, sensors and safety state
    alt health passed
        Health-->>UCM: confirm
        UCM->>RAUC: mark-good
        UCM->>UCM: persist COMMITTED
        UCM->>Outbox: closed / success with evidence
    else boot fallback or health failed
        Health-->>UCM: reject
        UCM->>RAUC: mark-bad or retain previous-good
        UCM->>UCM: persist ROLLED_BACK
        UCM->>Outbox: closed / failure with rollback evidence
    end
    Outbox->>DDI: retry until acknowledged
    DDI->>HawkBit: final result
```

## 8. Yocto/OpenEmbedded 中怎样集成

Yocto/OpenEmbedded 通过 `meta-rauc` 集成 RAUC。目标镜像包含 RAUC service、`system.conf`、keyring 和 Bootloader 适配；构建端通过 `bundle.bbclass` 生成签名 Bundle。

组成关系：

```text
meta-rauc
  -> RAUC client and service
  -> system.conf
  -> bootloader integration
  -> bundle.bbclass
  -> signed bundle generation
```

示意配置，设备名必须根据实际 BSP 修改：

```ini
# /etc/rauc/system.conf

[system]
compatible=zeron-qemuarm64-v1
bootloader=uboot
data-directory=/var/lib/rauc
bundle-formats=verity

[keyring]
path=/etc/rauc/keyring.pem

[slot.rootfs.0]
device=/dev/mmcblk0p2
type=ext4
bootname=A

[slot.rootfs.1]
device=/dev/mmcblk0p3
type=ext4
bootname=B
```

Bundle Recipe 示例：

```bitbake
inherit bundle

RAUC_BUNDLE_COMPATIBLE = "zeron-qemuarm64-v1"
RAUC_BUNDLE_FORMAT = "verity"
RAUC_BUNDLE_SLOTS = "rootfs"

RAUC_SLOT_rootfs = "zeron-l2-data-image"
RAUC_SLOT_rootfs[type] = "image"

RAUC_KEY_FILE = "${TOPDIR}/keys/development.key.pem"
RAUC_CERT_FILE = "${TOPDIR}/keys/development.cert.pem"
```

开发密钥只能用于 Demo。量产签名应位于隔离发布环境或 HSM，私钥不得进入 Git、Yocto Workspace、目标镜像或普通 CI Runner。

UCM Facade 应优先通过 RAUC D-Bus API 获取 operation、progress、result 和 Slot 状态，不应长期依赖解析 CLI 文本。

## 9. Unified Release Manifest

RAUC Bundle Manifest 只描述系统 Bundle 内部内容。整车更新还需要更高一层的 Unified Release Manifest，把系统、应用、模型、地图、标定和 MCU 绑定到同一个 `release_id`。

示意：

```yaml
schema_version: 1
release_id: zeron-l2-2026.08.001
issued_at: "2026-08-08T00:00:00Z"
expires_at: "2026-09-08T00:00:00Z"
vehicle_scope:
  product: l2-data
  hardware: [qemuarm64-v1]
  min_bootloader: "1.0.0"
policy:
  requires_parked: true
  min_soc_percent: 30
  driver_consent: required
components:
  - id: base-system
    type: rauc-bundle
    version: "1.1.0"
    digest: sha256:example
    compatible: zeron-qemuarm64-v1
    activation: reboot
    rollback: slot-fallback
  - id: data-ui
    type: oci-image
    version: "2.3.0"
    digest: sha256:example
    depends_on: [base-system]
    activation: service-restart
atomic_groups:
  - [base-system, data-ui]
```

生产 Manifest 需要：

- strict schema 和 canonical encoding；
- 发布者签名、角色和密钥轮换；
- 有效期、release counter 和 anti-rollback；
- 车型、硬件、BSP、Bootloader 和组件兼容性；
- 制品不可变 digest；
- 依赖 DAG、原子组和确定性 rollback plan；
- 资源预算、升级窗口、车辆条件和 HMI 策略；
- SBOM、VEX、provenance 和 evidence 引用。

## 10. 单域控与多 ECU 两阶段方案

### 10.1 单域控 UCM Facade

适用于 QEMU、Raspberry Pi 和早期 Jetson Demo：

```text
hawkBit
  -> aura-ota-agent / UCM Facade
       -> RAUC
       -> OCI Manager
       -> Content Manager
```

该阶段只有一个 Action Journal 和一个最终状态所有者，优先把系统 A/B 闭环做正确。

### 10.2 Vehicle UCM Master + Domain Subordinates

适用于 L4、多域控和多个 ECU：

```mermaid
flowchart TB
    HawkBit[Eclipse hawkBit] --> Master[Vehicle UCM Master<br/>Central Gateway or HPC]
    Master --> HPC[HPC UCM Subordinate<br/>RAUC + OCI + Model]
    Master --> Safety[Safety MCU Updater]
    Master --> Sensor[Sensor ECU Updater]
    Master --> Gateway[Gateway ECU Updater]
    HPC --> HPCHealth[HPC Health Contract]
    Safety --> SafetyHealth[Safety Health Contract]
    Sensor --> SensorHealth[Sensor Health Contract]
    Gateway --> GatewayHealth[Gateway Health Contract]
```

Vehicle UCM Master 负责全车依赖、许可、原子组和最终结果；每个 Subordinate 只负责本域安装与健康证明。

## 11. 对当前 `aura-ota-agent` 的具体改造

不建议继续扩展当前直接操作 `fw_setenv`、重启并提前声明成功的 SWUpdate 状态机。建议：

1. 新增持久 `ActionJournal` 和 `FeedbackOutbox`；
2. DDI client 接入 per-device mTLS 和 same-origin link policy；
3. Manifest 改为 strict schema 和签名 fail closed；
4. 将 SWUpdate handler 抽象为 `SystemInstaller` 接口；
5. 首个生产候选实现使用 `RaucInstallerAdapter`；
6. 新增独立 `ota-boot-confirm.service`；
7. 开机读取 journal、RAUC Slot 和 Boot 状态恢复 Action；
8. 健康通过后 mark-good，失败时确认回退；
9. 只有 commit 或 rollback 已确认后发送 terminal feedback；
10. OCI、Content 和 MCU 逐步接入同一 UCM Plan，但保持独立安装器。

建议接口：

```go
type SystemInstaller interface {
    Inspect(ctx context.Context) (SlotStatus, error)
    Verify(ctx context.Context, artifact Artifact) error
    Install(ctx context.Context, artifact Artifact) (InstallResult, error)
    MarkGood(ctx context.Context) error
    MarkBad(ctx context.Context) error
    Rollback(ctx context.Context) error
}
```

状态机和最终结果由 UCM Facade 所有，RAUC Adapter 只返回安装和 Slot 事实。

## 12. 多硬件落地策略

| 平台 | 第一验证目标 | 主要注意点 |
|---|---|---|
| QEMU ARM64 | 完整 A/B、重启恢复、mark-good/bad | 适合低成本状态机和断电故障注入 |
| Raspberry Pi 4/5 | U-Boot/分区、真实存储和掉电 | SD/eMMC 寿命、分区布局和启动脚本 |
| Jetson Orin Nano/AGX Orin | BSP/UEFI/Rootfs redundancy 适配 | Jetson 启动链、L4T/BSP 和厂商分区工具 |
| Qualcomm RB3 Gen 2 | 供应商 Boot Chain 与 Slot 适配 | BSP 开放度、分区签名、UEFI/ABL 和工具授权 |

推荐验证顺序：

```text
QEMU ARM64 -> Raspberry Pi -> Jetson Orin -> Qualcomm RB3 Gen 2
```

先固定 UCM 状态机、Manifest 和 Evidence Contract，再逐个平台替换 RAUC/Bootloader 适配。

## 13. 首次上线必须具备与可通过后续 OTA 演进的能力

### 13.1 判断原则：先解决 OTA 自举悖论

不能假设“先上线一个不安全或不可恢复的系统，以后再通过 OTA 补齐 OTA”。后续升级依赖的以下能力必须在出厂/首次上线版本中已经成立：

```text
可信启动
  -> 可恢复安装器
  -> 持久更新事务
  -> 独立启动确认
  -> 可信设备身份
  -> 签名制品验证
```

建议把车端软件分为三个层级：

| 层级 | 定位 | 更新原则 |
|---|---|---|
| Stage 0：Recovery/Trust Base | Bootloader、Secure Boot、A/B、Recovery、RAUC、Boot Confirm、硬件密钥 | 首版必须存在；自身升级必须依赖更低层或双份恢复机制 |
| Stage 1：Vehicle Update Control | UCM Facade、DDI Adapter、策略、Journal、Outbox、Health Contract | 首版必须有最小闭环，后续可持续升级 |
| Stage 2：Vehicle Applications | ROS 2 应用、EMOS、UI、模型、地图、标定和数据服务 | 主要通过后续 OTA 高频演进 |

Stage 0 不是绝对不可更新，而是不能让被更新对象成为自己的唯一恢复手段。例如 Bootloader 更新必须有双 Bootloader、ROM Recovery、UEFI Capsule recovery 或厂商救援链路；OTA Agent 自升级应由 RAUC/独立 Supervisor 完成，而不是仅靠 Agent 替换自身二进制。

### 13.2 无法依靠后续 OTA 补救的首版能力

以下能力如果首版没有，后续通常需要返厂、重新分区、物理刷机或更换硬件：

| 能力 | 为什么必须首次上线具备 |
|---|---|
| Secure Boot 信任根和生产密钥注册 | 未烧录/未配置的硬件信任根无法由不可信系统安全补建 |
| Bootloader 可回退或 Recovery 链路 | 更新失败后必须有不依赖新系统的恢复入口 |
| Rootfs A/B 与 Persistent Data 分区 | 后续很难在不停机、不丢数据情况下重新切分量产存储 |
| RAUC/等效最小系统安装器 | 后续系统更新需要一个已可信运行的 Stage 0 执行器 |
| Boot Slot 状态与 previous-good 语义 | 没有可靠 good/bad 状态就无法证明首启失败能回退 |
| 每设备硬件身份和安全密钥存储 | 共享 token 不能安全演进为量产设备身份 |
| 防回滚锚点 | 需要 TPM/HSM/安全存储或受保护计数器保存最低允许版本 |
| 最小 Action Journal | 首次系统更新就可能断电，不能等第二次更新再增加恢复能力 |
| 独立 Boot Confirm/Health Supervisor | 被更新应用不能成为自己唯一的成功判定者 |
| Factory Provisioning 和设备 Inventory | 首次上线必须知道 VIN/设备证书/硬件/BSP/Bootloader 的可信绑定 |
| Safety MCU 最小恢复 Bootloader | L4 安全 ECU 被刷坏后不能依赖 Linux 域控自救 |
| 足够的 Slot、下载、日志和回滚空间 | 存储布局和容量不足很难通过软件更新弥补 |

### 13.3 L2 第一次上线必须具备

这里区分纯数采 L2 与参与转向/制动的 L2 ADAS。只要更新对象会影响车辆控制或安全功能，就应提高到接近 L4 的更新门槛。

| L2 首发能力 | 纯数采/非控制 | 控制相关 L2 ADAS |
|---|---|---|
| Secure Boot 和签名镜像 | 必须 | 必须 |
| A/B Rootfs 和 previous-good 回退 | 必须 | 必须 |
| RAUC/等效 Stage 0 安装器 | 必须 | 必须 |
| per-device mTLS 设备身份 | 必须 | 必须 |
| Unified Release Manifest 最小签名校验 | 必须 | 必须 |
| 持久 Action Journal 和 Feedback Outbox | 必须 | 必须 |
| 驻车、电源、磁盘、网络前置条件 | 必须 | 必须 |
| 独立 post-boot 确认 | 必须 | 必须 |
| 数据分区保护和采集任务恢复 | 必须 | 必须 |
| 驾驶员通知/Consent | 按用户影响决定 | 必须按安全和法规策略实现 |
| Safety MCU 许可 | 可后续接入，但不能更新控制 ECU | 控制相关更新必须具备 |
| 多 ECU 原子编排 | 单域数采可后续补 | 涉及多个控制 ECU 时必须 |
| MRM/降级运行 | 一般不是首个数采 Demo 阻塞项 | 更新可能影响控制能力时必须定义 |

L2 首次上线允许简化的地方：

- 可以先使用单域控 UCM Facade，不要求 Vehicle UCM Master/Subordinate；
- 可以先只更新 Rootfs 和一个非安全关键 OCI 应用；
- 可以由人工维护窗口触发，不必首版实现复杂自动调度；
- 可以不首版实现差分下载、P2P、动态带宽和复杂 Dashboard；
- 纯数采设备可以保留人工物理恢复作为补充，但不能替代 A/B 自动回退。

### 13.4 L4 第一次上线必须具备

L4 的首发底座不能只比 L2 多一个 MCU Updater，而要建立“主功能失败时仍能进入安全状态”的独立闭环。

| L4 首发能力 | 要求 |
|---|---|
| L2 的全部首发底座 | 全部必须 |
| Vehicle UCM Master 或等效整车更新协调者 | 必须有唯一全车事务所有者 |
| Domain/ECU Subordinate 状态接口 | 必须能报告 prepare/install/activate/confirm/rollback |
| 多 ECU 依赖 DAG 和原子组 | 必须在激活前确定完整计划 |
| Safety MCU 独立更新许可 | Linux UCM 不能单方面决定安全关键更新 |
| Safety MCU Recovery/双 bank | MCU 更新失败不得失去最小安全控制能力 |
| MRM 和更新失败安全策略 | 更新失败、版本不一致和健康失败都要有确定性动作 |
| 独立 Health Supervisor/PHM | 必须与被更新智驾应用隔离 |
| 车辆运行模式锁 | 自动驾驶激活、车辆运动或不安全状态下禁止相关激活 |
| 版本兼容与全车 Inventory | HPC、MCU、传感器 ECU、模型、地图和标定必须一致可追踪 |
| 完整安装/回滚 Evidence | 支持安全分析、准入、召回和现场追溯 |
| SIL/HIL/实车故障注入基线 | 首次生产发布前验证断电、弱网、错误版本和回滚失败 |

L4 可以后续扩展策略和效率，但不能后装以下“安全骨架”：

- 独立 Safety Domain；
- MRM 触发链；
- MCU Recovery Bootloader；
- 多域控版本兼容 contract；
- 独立首启/功能确认通道；
- 不依赖主 Linux 的车辆安全模式入口。

### 13.5 可以通过后续 OTA 自升级的能力

前提是 Stage 0、签名策略、兼容性检查和回滚闭环已经存在。

| 可后续演进能力 | 推荐承载方式 |
|---|---|
| UCM 策略、状态机缺陷修复 | RAUC 系统 Bundle 或独立受监督 Agent 更新 |
| hawkBit DDI 协议适配和字段扩展 | Stage 1 UCM/DDI 更新 |
| 更丰富的车辆前置条件 | Condition Provider 插件或系统 Bundle |
| HMI 通知、Consent UX | OCI/HMI 应用更新 |
| 新 ROS 2 节点和数据采集能力 | OCI 或系统 Bundle，取决于确定性要求 |
| EMOS/EmbodiedAgents 与 Web UI | OCI 应用更新 |
| AI 模型、地图和标定 | 专用 Content/Model Manager |
| Health Contract 和诊断规则 | 签名策略包或系统 Bundle |
| OTA Dashboard、报表和告警 | 云端服务更新 |
| 灰度策略、审批流程和 Campaign 模板 | hawkBit/车队平台更新 |
| Delta、断点续传、CDN、P2P 和带宽调度 | 后端、DDI Adapter 和下载器升级 |
| SBOM/VEX/Evidence schema 扩展 | 发布流水线和 Evidence Agent 更新 |
| 新的非安全关键 Installer Adapter | 通过签名系统 Bundle加入，并受 UCM 白名单约束 |
| 证书、CA 和在线签名密钥轮换 | 使用首版已经存在的可信轮换协议 |

不能把“可后续升级”理解为任意热插拔代码。新增 Installer、诊断命令或权限必须通过签名系统 Bundle 和 Release Manifest 白名单进入，不能从 hawkBit metadata 动态下载并执行未纳入基线审查的插件。

### 13.6 建议的首发制品内容

#### L2 数采首发镜像

```text
Secure Boot / Bootloader Recovery
RAUC A/B + Boot Confirm
Persistent Data Partition
per-device mTLS Identity
Minimal UCM Facade
Action Journal + Feedback Outbox
Signed Manifest Verifier
Park/Power/Disk/Network Preconditions
System and Data-Service Health Contract
Minimal Diagnostics and Evidence
One known-good native data plane
Optional one signed OCI UI application
```

#### L4 首发镜像与 ECU 基线

```text
All L2 trust and recovery components
Vehicle UCM Master
Domain/ECU update contracts
Safety MCU permission and recovery path
Multi-ECU compatibility inventory
Independent Health Supervisor / PHM
MRM and degraded-mode integration
Signed system/OCI/model/content/MCU installers
Deterministic activation and rollback plan
SIL/HIL/vehicle-tested evidence baseline
```

### 13.7 推荐首发顺序

不要首次上线就同时更新系统、容器、模型和 MCU。推荐：

```text
Step 1：首发镜像固化 Stage 0 Trust/Recovery Base
Step 2：第一次 OTA 只验证 RAUC A/B + reboot + mark-good/rollback
Step 3：加入 OCI 应用更新
Step 4：加入模型/地图/标定更新
Step 5：加入单个非安全 MCU 更新
Step 6：加入 Safety MCU 和多 ECU 原子编排
```

L4 在进入真实无人驾驶运行前必须完成 Step 6；L2 纯数采试点可以在 Step 3 后开始封闭场地验证。

## 14. 40 GiB WSL2 下的最小有价值 Demo

### 14.1 本地无镜像状态机 Demo

1. 使用 `httptest` 模拟 hawkBit DDI；
2. 使用几 KiB 的签名 Unified Release Manifest；
3. 使用 Fake RAUC Adapter 模拟 install/reboot/mark-good；
4. 使用 SQLite 保存 Action Journal 和 Feedback Outbox；
5. 测试重复 Action、进程 kill、断网、取消、过期和恢复；
6. 验证重启前绝不发送 success。

### 14.2 远程 CI/QEMU A/B Demo

1. 构建最小 Scarthgap/Jazzy QEMU ARM64 镜像；
2. 建立 A/B rootfs 和 persistent data；
3. 生成开发签名 RAUC Bundle；
4. 模拟 hawkBit assignment；
5. 安装到 inactive Slot 并重启；
6. 新 Slot 健康后 mark-good；
7. 注入首启失败并验证自动回退；
8. 导出 Action、Slot、健康和 Feedback Evidence。

## 15. 最小验收标准

| 场景 | 预期结果 |
|---|---|
| 正常更新 | 新 Slot 健康后才 success |
| Bundle 签名错误 | 安装前拒绝，不改变 Slot |
| compatible 不匹配 | 安装前拒绝 |
| 下载中断 | 可重试，不进入 installing |
| Agent 安装中被 kill | 重启后从 Journal 确定性恢复 |
| 写入完成后断电 | 启动后识别 pending Action |
| 新 Slot 无法启动 | Bootloader 回退 previous-good |
| 新 Slot 服务不健康 | mark-bad/rollback 并报告 failure |
| hawkBit 暂时不可达 | Outbox 持久保存并最终补报 |
| 重复 Action | 不重复安装或破坏当前事务 |
| Cancel | 按当前阶段 defer、abort 或确定性恢复 |

## 16. 与现有文档的关系

| 文档 | 回答的问题 |
|---|---|
| `docs/ota-hawkbit-assessment.md` | hawkBit 后端是否适合、当前 fork 缺什么 |
| `docs/aura-ota-agent-gap-analysis.md` | 当前车端 Agent 已有什么、量产还缺什么 |
| `docs/rauc-ucm-ota-architecture.md` | hawkBit、UCM Facade、RAUC 和健康确认怎样组成闭环 |
| `config/ota-stack.yaml` | OTA 责任、当前决策和强制生产控制 |
| `docs/china-compliance-toolchain.md` | OTA 如何进入国标、SUMS、准入和召回证据体系 |

## 17. 参考

- AUTOSAR Adaptive Platform：<https://www.autosar.org/standards/ap>
- GB 44496-2024 国家标准信息：<https://openstd.samr.gov.cn/>
- UNECE UN Regulation No. 156：<https://unece.org/transport/vehicle-regulations-wp29/standards/addenda-1958-agreement-regulations-141-160>
- ISO 24089 Road vehicles — Software update engineering：<https://www.iso.org/standard/77796.html>
- RAUC Documentation：<https://rauc.readthedocs.io/>
- RAUC Source：<https://github.com/rauc/rauc>
- meta-rauc：<https://github.com/rauc/meta-rauc>
- Uptane：<https://uptane.org/>
