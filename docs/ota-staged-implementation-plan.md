# L2/L4 OTA 分阶段实施计划

## 1. 目标与当前约束

本文基于以下真实现状制定 OTA Stage 0–4 实施计划：

- L2 数采服务当前通过 Docker 启动；
- L4 智驾服务当前也通过 Docker 启动；
- Yocto 主线是 Scarthgap + ROS 2 Jazzy，Kirkstone + Humble 仅用于存量维护；
- `kas/features/ota-*.yml` 已能加入 `meta-rauc` 和 `rauc` 客户端；
- `kas/features/containers-*.yml` 当前只安装 containerd/runc，而现有 L2/L4 服务启动流程依赖 Docker API/CLI；
- 当前尚无 A/B 分区、WIC、RAUC `system.conf`、Bundle Recipe、Bootloader 适配、Boot Confirm 和签名 keyring；
- `aura-ota-agent` 已有 hawkBit DDI、多模式更新和容器切换原型，但存在 P0 安全与事务缺口；
- 当前 WSL2 只允许本项目使用 40 GiB，不能在本地直接构建 OTA/ROS/容器完整镜像；
- 首个系统 OTA 验证目标应为 QEMU ARM64，硬件顺序为 Raspberry Pi、Jetson Orin、Qualcomm RB3 Gen 2。

因此当前状态不是“已经有 RAUC OTA”，而是：

> **已有 RAUC Layer 接入入口，但尚未形成任何可安装、可启动、可确认、可回滚的系统 OTA 产品。**

## 2. Docker 现状下的双通道 OTA

L2 和 L4 都使用 Docker 启动服务，不代表所有软件都应该通过 Docker 更新。量产车端必须区分两个主要通道。

```mermaid
flowchart TB
    HawkBit[Eclipse hawkBit Campaign] --> UCM[Vehicle Update Manager<br/>UCM Facade]

    UCM --> SystemPath[System OTA Path]
    UCM --> AppPath[OCI Application OTA Path]

    SystemPath --> RAUC[RAUC Signed A/B Bundle]
    RAUC --> Native[Native Trusted Base<br/>Boot/BSP/Kernel/Drivers/Runtime/UCM]

    AppPath --> OCI[OCI Installer]
    OCI --> L2[L2 Data Collection Containers]
    OCI --> L4[L4 Autonomous Driving Containers]

    Native --> Runtime[Docker/containerd Runtime]
    Runtime --> L2
    Runtime --> L4

    Health[Native Health Supervisor] --> UCM
    Health --> Runtime
    Safety[Safety MCU / Vehicle Mode] --> UCM
```

### 2.1 必须放在 Yocto/RAUC 系统底座中的能力

即使业务全部运行在 Docker 中，下列组件也必须是 Native Trusted Base，不能只存在于业务容器：

- Bootloader、Secure Boot、A/B Slot 和 Recovery；
- Kernel、设备树、GPU/NPU、CAN、摄像头和传感器驱动；
- Docker/containerd/runc 运行时及其安全配置；
- RAUC 和 Boot Confirm；
- UCM 核心状态机、Action Journal 和 Feedback Outbox；
- per-device mTLS、证书和密钥访问；
- 独立 Health Supervisor；
- 时间同步、日志和最小诊断；
- 车辆模式接口、Safety MCU 通道和 L4 MRM 触发接口；
- 能在 Docker 无法启动时恢复系统和重新部署业务容器的最小工具。

核心 UCM/RAUC 链不应放进 Docker，否则 Docker daemon、镜像、volume 或网络损坏时，车辆会同时失去业务服务和修复业务服务的能力。

### 2.2 适合通过 OCI/Docker 更新的能力

- L2 数据采集、编码、记录、上传和 Web UI；
- L4 感知、定位、规划等当前 Docker 化智驾服务；
- EMOS、EmbodiedAgents、VLM/LLM Adapter；
- 非安全关键云连接器、运营工具和可视化；
- 与底座 ABI、驱动和安全策略兼容的 ROS 2 应用。

### 2.3 L4 Docker 的额外约束

L4 智驾服务虽然以 Docker 运行，但其镜像、启动参数和资源配置属于安全相关配置：

- 禁止 `latest` 和可变 tag，必须使用 immutable digest；
- 镜像必须签名并在车端 fail-closed 验证；
- 容器启动 manifest、device、volume、network、capability 和资源限制必须签名；
- host network、privileged、Docker socket 和 host bind mount 必须逐项评审；
- 必须保留 previous-good image 和 previous-good runtime manifest；
- 新容器需经过 smoke、shadow、功能健康和 soak；
- Docker 服务失败不能影响 Safety MCU、MRM 和系统回滚入口；
- L4 控制输出必须继续经过 Native/Safety Gateway 或 Safety MCU 仲裁，不能由容器绕过。

### 2.4 当前容器运行时差距与决策

当前 Yocto 骨架的 `containers` feature 是 containerd/runc 基础，并不等同于现网服务使用的 Docker Engine、Docker CLI、Compose 或 Docker API。现有 `docker run`、Docker socket 和启动脚本不能假设在新 Yocto 镜像中直接可用。

Stage 0 必须在以下两条路径中明确选择：

| 路径 | 优点 | 风险与代价 | 建议 |
|---|---|---|---|
| 短期 Docker 兼容 | 最少改动复用现有 L2/L4 启动脚本和镜像 | daemon/root/socket 攻击面较大，需要额外加固 | 首个 L2/L4 Yocto 实机版本推荐 |
| 迁移 containerd/Kanto | 更接近长期 SDV desired-state 和最小运行时 | 需要重写 Docker API、Compose、启动脚本和运维工具 | Stage 2 后独立迁移项目 |

推荐策略：

1. Stage 0 的 QEMU `base` 镜像只验证 container runtime 最小存活，不承诺运行全部现有业务；
2. 第一个 L2/L4 实机 Stage 0 镜像采用 Yocto 分支支持的 Docker/Moby 兼容实现，优先保持当前启动方式；
3. 在 UCM 和 OCI Manager 中定义 Runtime Adapter，禁止上层直接依赖具体 Docker CLI；
4. Stage 2 再评估迁移 Kanto/containerd，迁移前后均保持同一 signed runtime manifest 和 previous-good 语义；
5. `kas/products/l2-data.yml` 和 `l4-autonomy.yml` 当前不会自动启用 `containers`，后续应增加受控 deployment profile，避免构建出无法启动现有业务的产品镜像。

目标接口：

```text
OCI Manager
  -> Runtime Adapter
       -> Docker/Moby Adapter       # 近期兼容
       -> containerd/Kanto Adapter  # 中长期目标
```

## 3. Stage 总体规划

| Stage | 名称 | 主要目标 | L2 准入 | L4 准入 |
|---|---|---|---|---|
| Stage 0 | Trust & Recovery Base | 系统可签名安装、重启确认和自动回退 | 生产首版必需 | 生产首版必需 |
| Stage 1 | Vehicle Update Control | UCM、hawkBit、事务、前置条件和证据闭环 | 小规模车队必需 | 必需 |
| Stage 2 | OCI Application Update | L2/L4 Docker 服务安全切换和回滚 | 可进入 L2 封闭试点 | 仅算法更新原型 |
| Stage 3 | Multi-ECU & L4 Safety | Safety MCU、多 ECU 原子编排、MRM | 控制相关 L2 按需 | 真实 L4 必需 |
| Stage 4 | Production Operations | SUMS、准入、召回、HA、HSM 和车队规模化 | 量产必需 | 量产必需 |

Stage 是信任和能力层级，不要求所有开发活动严格串行。例如可以提前开发 OCI Manager，但在 Stage 0/1 Gate 关闭前不能把它作为量产 OTA 通道。

### 3.1 实际三个车端仓库的 Stage 落点

基于 `/home/my/autodrive/aura-ota-agent`、`/home/my/autodrive/zota-cli` 和 `/home/my/autodrive/mcu-updater` 的联合静态审计，后续实现必须先固定以下边界：

| 仓库 | 目标定位 | Stage 0 | Stage 1 | Stage 2 | Stage 3 |
|---|---|---|---|---|---|
| `aura-ota-agent` | 唯一 Vehicle Update Manager / UCM Facade | 只定义 Boot Confirm、previous-good 和 Docker Bootstrap 接口 | DDI、mTLS、Journal、Outbox、Manifest、RAUC Adapter 和唯一事务锁 | Docker/OCI candidate、active、previous 和健康合约 | Vehicle UCM Master、多 ECU DAG、Safety/MRM 联动 |
| `zota-cli` | 经认证本地 IPC 的运维客户端 | 只读状态原型 | 删除第二 DDI Poller 和直接执行路径，改为 UCM Client | Rollback、Pause、Resume 只能提交 UCM 请求 | 只展示 ECU 状态和提交受控授权请求 |
| `mcu-updater` | 无云端权限的受控 ECU 执行器 | 不进入 | 冻结接口，生产 Flash 保持关闭 | 不参与 Docker 应用事务 | strict、签名、readback、版本/Bank/运行态确认、unknown-state 和 recovery |

当前必须阻断的旁路包括 `zota-cli run`、`update`、`apply`、直接 Docker/Archive Rollback 和 `mcu flash`。证书签发、USB Provisioning、Fleet Registry 和 EOL Runner 应拆分为工厂工具，不进入量产车端镜像。完整依据和代码位置见 `docs/vehicle-ota-service-integration-analysis.md`。

## 4. Stage 0：Trust & Recovery Base

### 4.1 为什么 Stage 0 必须包含这六项能力

Stage 0 的目标不是提供丰富的 OTA 功能，而是保证车辆在更新失败、断电、系统损坏或 Docker 无法启动时，仍然存在一条不依赖业务应用的恢复路径。

```text
A/B 提供可退回的旧系统
RAUC Bundle 提供可信且可重复的安装单元
Bootloader 决定启动新系统还是 previous-good
Boot Confirm 判断新系统是否真的成功
previous-good 保存最后一个经过确认的可用状态
Docker Bootstrap 恢复当前 L2/L4 业务服务
```

六项能力不是相互独立的功能列表，而是一条闭环：

```mermaid
flowchart LR
    Bundle[Signed RAUC Bundle] --> Install[Install to Inactive Slot]
    Install --> Bootloader[Bootloader Selects Candidate]
    Bootloader --> Candidate[Boot Candidate System]
    Candidate --> Confirm[Native Boot Confirm]
    Confirm -->|pass| Good[Mark as previous-good]
    Confirm -->|fail| Rollback[Boot previous-good]
    Good --> Docker[Start Known-good Docker Runtime and Services]
    Rollback --> Docker
```

#### A/B：为什么必须

A/B 表示设备同时保留两个可启动系统 Slot：当前运行 Slot 和非活动 Slot。更新只写非活动 Slot，不覆盖正在工作的系统。

解决的问题：

- 新 Rootfs、Kernel 或驱动损坏时仍保留旧系统；
- 写入过程中断电不会直接破坏当前运行 Slot；
- 可以在重启时切换，而不是在线覆盖正在使用的文件；
- 为自动回滚提供实际可启动的目标。

如果没有 A/B：

- 系统更新相当于原地覆盖；
- 中途断电可能同时失去新旧系统；
- Rootfs 无法启动时通常只能物理刷机或返厂；
- Docker 镜像再完整也无法修复不能启动的 Linux。

A/B 的代价是需要更多存储空间，但这是量产可恢复系统的必要成本。L2 和 L4 的业务都依赖 Linux 和 Docker，因此两者都需要系统级 A/B。

#### RAUC Bundle：为什么必须

RAUC Bundle 是系统 OTA 的受控交付单元，包含待安装镜像、Manifest、兼容标识、摘要和签名信息。

解决的问题：

- 验证系统镜像是否来自受信任发布者；
- 保证下载内容在传输和存储过程中没有被修改；
- 检查 Bundle 是否适用于当前硬件和产品；
- 将安装内容和安装规则固定为可审计制品；
- 避免由 Agent 自己拼接 `dd`、分区和 Bootloader 命令。

如果没有签名 Bundle：

- hawkBit 中的 URL 或 hash 不能独立证明发布者身份；
- 错误硬件镜像可能被写入车辆；
- 安装行为分散在脚本中，难以重复、测试和审计；
- 无法建立可靠的 SBOM、provenance 和 release ID 证据链。

RAUC Bundle 只负责系统制品。L2/L4 Docker 镜像仍通过 OCI 通道更新，但必须由同一个 Unified Release Manifest 绑定兼容关系。

#### Bootloader：为什么必须

RAUC 可以把镜像写入 Slot，但真正决定下一次从哪个 Slot 启动的是 Bootloader 或 BSP 启动链。

解决的问题：

- 指定 candidate Slot；
- 记录启动次数和启动失败；
- candidate 多次启动失败时自动回到 previous-good；
- 在 Linux 完全无法运行时仍能执行回退；
- 为 Recovery 或厂商救援模式提供入口。

如果只安装 RAUC、不完成 Bootloader contract：

- 镜像可能写入成功但设备仍一直启动旧 Slot；
- Agent 可能错误判断当前 Slot；
- 新 Slot 启动失败后没有更低层自动回退；
- Linux 已经损坏时，Linux 内的 OTA Agent 无法自救。

因此 Stage 0 必须验证“RAUC 观察到的 Slot、Bootloader 设置的 Slot、内核实际启动的 Rootfs”三者一致，不能像当前 SWUpdate 原型一样在识别失败时默认猜测 A/B。

#### Boot Confirm：为什么必须

新 Slot 能进入 Linux 不等于更新成功。Boot Confirm 是与业务容器隔离的 Native 服务，用于判断新系统是否达到最小可用状态。

最小检查包括：

- 当前启动 Slot 是否等于 pending candidate；
- Rootfs 和 Persistent Data 是否可读写；
- RAUC、systemd、网络和时间服务是否正常；
- Docker/containerd runtime 是否能启动；
- UCM Journal 是否可恢复；
- L4 平台还需检查 Safety MCU/车辆模式最小通信。

如果没有 Boot Confirm：

- 系统可能只启动到一半就被当成成功；
- Docker daemon、驱动或数据分区损坏不会触发回退；
- hawkBit 会显示 success，但车辆实际不可用；
- Bootloader 不知道何时可以停止尝试 candidate。

Boot Confirm 必须独立于 L2/L4 业务容器。业务容器是否达到完整功能健康，可以由 Stage 1/2 Health Contract 继续确认；但即使业务镜像损坏，Stage 0 仍应能够修复或回滚它。

#### previous-good：为什么必须

`previous-good` 不是简单的“上一个版本”，而是最后一个经过 Boot Confirm 和必要健康检查、被明确提交为可用的系统与业务恢复基线。

需要保存：

- previous-good Rootfs Slot；
- previous-good 系统版本和 Bundle digest；
- previous-good Docker runtime 配置；
- L2/L4 previous-good OCI image digest；
- previous-good 容器启动 Manifest；
- 与之兼容的模型、地图、标定和配置版本；
- commit 时间和健康证据。

如果只保留“previous”而不确认“good”：

- 可能回退到一个本来就损坏或未完成验证的版本；
- 系统回退了，但 Docker 镜像、模型或配置仍是新版本，产生不兼容；
- 多次失败更新可能覆盖唯一可用恢复点；
- image GC 可能提前删除真正可用的旧镜像。

Stage 0 先建立系统 Slot 和已知良好 Docker Bootstrap；Stage 1/2 再扩展为全 Release 的 previous-good 组合。

#### Docker Bootstrap：为什么必须

当前 L2 数采和 L4 智驾业务都通过 Docker 启动。RAUC 回退到可启动 Linux 后，如果没有容器运行时、启动 Manifest 和已知良好业务镜像，车辆仍然没有数采或智驾服务。

Docker Bootstrap 至少包括：

- 可启动的 Docker/Moby 或目标 OCI runtime；
- 固定版本 daemon/runtime 配置；
- immutable digest 的启动 Manifest；
- previous-good L2/L4 镜像来源；
- 与容器生命周期分离的数据 Volume；
- Docker 启动失败时 Native Supervisor 的诊断和恢复入口。

如果没有 Docker Bootstrap：

- 系统 A/B 回退成功，但业务服务无法恢复；
- 车辆可能必须联网重新拉取大镜像才能恢复；
- Registry、证书或网络故障会阻止本地恢复；
- L2 可能停止采集，L4 必须长期禁止自动驾驶；
- 无法证明 previous-good 是完整可工作的车辆软件组合。

Stage 0 的 Docker Bootstrap 不需要实现完整灰度、shadow 和多容器原子更新，只需要保证“系统恢复后，可以启动一个已知良好的业务基线”。完整 OCI 生命周期放在 Stage 2。

对于 L4，Docker Bootstrap 只表示智驾软件恢复到可诊断、可验证状态，不表示车辆可以自动重新进入 L4。重新激活仍必须经过 Stage 3 的 Safety MCU、PHM、全车版本一致性和 MRM Gate。

#### 六项之外的真实首发补充项

前述六项构成恢复主链，但结合当前三个实际车端仓库，Stage 0 首发还必须补齐以下基础能力，否则 Stage 1 无法通过 OTA 安全补上自身地基：

| 补充能力 | Stage 0 最小要求 | 原因 |
|---|---|---|
| Native Recovery Control Plane | Rootfs 原生安装最小恢复、Boot Status 和 Docker Bootstrap Supervisor，不依赖业务 Docker | 当前 Agent/CLI 能力过度依赖应用层；Docker 损坏时必须仍可诊断和恢复 |
| Persistent Activation Record | 持久保存 pending Slot、boot attempt、Bundle digest、previous-good 和确认结果 | RAUC 写完和 Linux 重启之间必须能恢复同一事务，不能只依赖内存或 PID 文件 |
| Secure Boot 与反回滚锚点 | Demo 使用开发密钥；产品镜像预留/实现硬件信任根、版本计数器和密钥撤销路径 | Secure Boot、设备密钥和反回滚无法指望系统失陷后再通过普通 OTA 安全植入 |
| 设备身份安全落点 | 定义每车密钥、证书、CA、TPM/TEE/HSM/受保护文件的生产灌装位置 | Stage 1 才启用 DDI mTLS，但身份和密钥安全存储必须由首发系统提供 |
| Persistent Data Schema | 定义 OTA Journal、Docker Volume、日志、下载缓存、配置和数据迁移/回退规则 | A/B 只回退 Rootfs，不会自动回退共享 Data；错误迁移可能同时破坏 A/B 两个系统 |
| Bootloader 自身更新策略 | Stage 0 默认禁止通过普通 Rootfs Bundle 更新 Bootloader；量产前定义冗余 Boot Chain 或物理恢复 | Rootfs A/B 不能修复被写坏的 Bootloader、UEFI、MB1/MB2 或厂商启动固件 |
| Recovery/Factory Initialization | 定义首刷 Slot 初始化、首次 mark-good、compatible、硬件版本和恢复介质 | 新车出厂状态不能假设已经存在可靠 previous-good |
| 两级健康确认 | 平台级确认检查 Kernel、Data、RAUC、设备身份、Docker runtime 和 Bootstrap；业务功能健康留给 Stage 1/2 | 既不能在平台半坏时 mark-good，也不能让 Boot Confirm 永久依赖全部 L2/L4 容器 |
| 存储与 GC 预算 | 同时容纳 active Rootfs、candidate Rootfs、Bundle staging、active/previous OCI 和 Evidence | 磁盘不足必须在写入前拒绝，GC 不得删除 previous-good |
| 分硬件 Boot Adapter | QEMU、Jetson、Raspberry Pi、Qualcomm 分别实现和验证 Slot/Boot State Adapter | 不同 BSP 的 U-Boot、UEFI、厂商 Boot Chain 和存储布局不能共用一个未经验证的 WIC 契约 |

因此，Stage 0 不是“安装一个 RAUC 包”，而是：

```text
可信启动根
  + 可回退系统存储
  + 可持久恢复的激活状态
  + 独立 Native 恢复控制面
  + 离线可恢复的 Docker 业务基线
  + 分硬件 Boot Adapter
  + 故障注入和首发证据
```

### 4.2 六项能力缺一时的故障结果

| 缺失能力 | 典型结果 |
|---|---|
| A/B | 更新中断可能破坏唯一 Rootfs，只能物理恢复 |
| Signed RAUC Bundle | 无法可信判断来源、适用硬件和安装内容 |
| Bootloader contract | 写入新 Slot 后无法可靠切换或自动回退 |
| Boot Confirm | 半启动或平台损坏被误报为更新成功 |
| previous-good | 有回滚动作但没有可信可用的回滚目标 |
| Docker Bootstrap | Linux 恢复但 L2/L4 业务服务无法恢复 |

### 4.3 当前基线

| 项目 | 当前情况 | Stage 0 判断 |
|---|---|---|
| `meta-rauc` | KAS 中按 Kirkstone/Scarthgap 分支加入 | 只有 Layer 入口 |
| RAUC 客户端 | `IMAGE_INSTALL:append = " rauc"` | 只能安装命令，不能完成 OTA |
| Source pin | 使用 release branch | 必须固定 commit |
| A/B 分区 | 不存在 | 必须新增 |
| Persistent Data | 未定义 OTA 专用布局 | 必须新增 |
| RAUC system.conf | 不存在 | 必须新增并按 Machine 生成 |
| Bundle Recipe | 不存在 | 必须新增 |
| Keyring/签名 | 不存在 | 必须新增开发/生产两套流程 |
| Bootloader contract | 不存在 | 必须先完成 QEMU 技术验证 |
| Boot Confirm | 不存在 | 必须新增独立 systemd 服务 |
| Persistent Activation Record | 不存在 | Stage 0 必须提供最小 pending/attempt/previous-good 持久记录 |
| Secure Boot/反回滚 | 尚未实现 | Demo 使用开发信任链；产品首发前必须闭环 |
| 设备身份安全存储 | 尚未定义 | Stage 0 固化灌装与存储落点，Stage 1 接入 DDI mTLS |
| Native Recovery Service | 不存在 | Stage 0 加入最小恢复、Boot Status 和 Docker Bootstrap；完整 UCM 放在 Stage 1 |
| `aura-ota-agent` Yocto Recipe | 不存在 | Stage 0 可先提供最小 Native 包装，Stage 1 演进为完整 UCM Facade |
| Bootloader 更新/Recovery 策略 | 未定义 | 普通 Bundle 默认不得更新 Bootloader，量产前定义冗余或物理恢复 |
| OTA 构建验证 | 当前 40 GiB 环境未执行 | 放到远程 Builder |

### 4.4 Stage 0 架构决策

1. 主线只实现 Scarthgap/Jazzy；Kirkstone/Humble 后续按必要性回移。
2. 第一目标 Machine 固定为 `qemuarm64`。
3. 使用现有 `my-autodrive-base-image` 作为 Stage 0 验证镜像，不先扩大 ROS 2 内容。
4. 使用 A/B Rootfs + Persistent Data；Recovery 是否独立分区在 QEMU Spike 后确定。
5. RAUC 只负责系统 Bundle，Docker 镜像不塞入每次 Rootfs Bundle。
6. 系统启动确认由独立 Native `ota-boot-confirm.service` 完成。
7. Stage 0 提供最小 Native Recovery Control Plane；完整 DDI、Campaign、策略和多制品 UCM 仍在 Stage 1。
8. Bootloader、UEFI 和厂商启动固件默认不进入普通 RAUC Rootfs Bundle，除非对应硬件已有冗余启动链和故障恢复证明。
9. 平台 Boot Confirm 与业务 Health Contract 分层；平台确认必须验证 Docker runtime 和 previous-good Bootstrap 能力，但不自动授权 L4。
10. 每个真实硬件平台都要重新关闭 Stage 0 Gate，QEMU 结果不能直接替代 Jetson、Raspberry Pi 或 Qualcomm 的 Boot Chain 验证。
7. 开发私钥不进入 Git；仓库只允许保存开发公钥证书或生成说明。
8. 生产 Secure Boot、RAUC Bundle Sign 和设备身份使用不同密钥角色。

### 4.5 Stage 0 建议文件结构

```text
meta-my-autodrive/
  conf/machine/include/
    my-autodrive-rauc.inc
  recipes-core/packagegroups/
    packagegroup-my-autodrive-ota.bb
  recipes-core/rauc/
    rauc-config_1.0.bb
    files/system.conf.in
    files/development-keyring.pem
  recipes-core/ota-boot-confirm/
    ota-boot-confirm_1.0.bb
    files/ota-boot-confirm.service
    files/ota-boot-confirm
  recipes-core/images/
    my-autodrive-recovery-image.bb        # QEMU Spike 后决定是否首版加入
  recipes-bundles/
    my-autodrive-system-bundle.bb
  wic/
    my-autodrive-ab.wks.in

kas/features/
  ota-scarthgap.yml
  ota-kirkstone.yml

config/
  ota-stage-plan.yaml
```

### 4.6 Stage 0 工作包

#### S0-WP0：冻结设计输入

- 固定 Poky、meta-openembedded、meta-ros、meta-rauc commit；
- 选择 QEMU Bootloader/Slot 状态适配方式；
- 定义 A/B/Data 分区容量和升级最大制品；
- 定义 `compatible` 命名规则；
- 定义 development CA、production signing 和 key rotation 角色；
- 定义 Secure Boot、设备身份安全存储和 anti-rollback anchor；
- 定义 Bootloader/UEFI/厂商固件的更新禁止项、冗余项和物理恢复路径；
- 建立 QEMU、Jetson、Raspberry Pi 和 Qualcomm 的 Boot Adapter/存储差异矩阵；
- 定义掉电和 previous-good 状态机。

输出：ADR、锁定 manifest、分区表、Bootloader contract、密钥角色表。

#### S0-WP1：Yocto RAUC 基础配方

- 新增 `packagegroup-my-autodrive-ota`；
- `ota` feature 从直接安装 `rauc` 改为安装 OTA packagegroup；
- 添加 machine-specific `system.conf`；
- 公钥 keyring 编入镜像；
- 添加 RAUC systemd service 和最小诊断命令；
- `my-autodrive-base-image` 在启用 OTA feature 时包含 Stage 0 包。

输出：BitBake parse 成功、Rootfs 包清单、配置安装路径检查。

#### S0-WP2：A/B WIC 与 Bootloader

- 创建 `my-autodrive-ab.wks.in`；
- 建立 Rootfs A、Rootfs B 和 Persistent Data；
- 明确 Slot bootname、启动次数和 previous-good；
- 定义首次出厂 Slot 初始化和 first-good 流程；
- 在 Persistent Data 中保存 pending Bundle、boot attempt、previous-good 和确认记录；
- 定义共享 Data schema、版本迁移、失败恢复和跨 Slot 兼容策略；
- 验证 Bootloader 状态读写与实际启动分区一致；
- 无法识别 Slot 时 fail closed，不允许默认猜测 A/B。

输出：WIC 制品、分区检查报告、连续启动与回退报告。

#### S0-WP3：签名 Bundle

- 新增 `my-autodrive-system-bundle.bb`；
- Bundle `compatible` 与目标 Machine 一致；
- 生成 `.raucb`、manifest、digest 和构建信息；
- 验证错误签名、错误 compatible、损坏 Bundle 均在写入前拒绝；
- 生产流程只接收外部签名，不在普通 Builder 持有生产私钥。

输出：开发签名 Bundle、验证报告、签名责任边界。

#### S0-WP4：Boot Confirm 与恢复

- 新增 `ota-boot-confirm.service`；
- 开机识别当前 Slot、pending update 和 previous-good；
- 检查 Kernel/Rootfs、Persistent Data、RAUC、设备身份落点、Docker runtime 和最小平台服务；
- 健康通过后 mark-good；
- 超时或失败时 mark-bad/触发回退；
- Boot Confirm 不依赖 L2/L4 业务容器成功启动后才能运行。
- 增加最小 Native Recovery/Bootstrap Supervisor 和本地只读状态接口；
- 明确平台 mark-good 与 L2/L4 业务 commit、L4 再授权之间的两级状态关系。

输出：正常 commit、首启失败、服务失败和回退证据。

#### S0-WP5：Docker 首发 Bootstrap

因为 L2/L4 均依赖 Docker，Stage 0 镜像必须同时提供：

- 固定版本 Docker/containerd/runc；
- 明确并实现 Docker/Moby 兼容路径，或完成现有启动脚本的 containerd/Kanto 迁移；
- 受控 daemon 配置、data-root 和日志策略；
- 独立 persistent Docker data 或可重建 image cache；
- 至少一个 previous-good L2/L4 OCI image 的预加载或离线恢复包；
- 使用 immutable digest 的启动 manifest；
- Docker 无法启动时仍可通过 Native UCM/RAUC 修复；
- 数据 volume 与容器生命周期分离。
- 计算 Rootfs A/B、Bundle staging、Docker active/previous、日志和 Evidence 的最坏存储预算；
- GC 策略在 commit/soak 前禁止删除 previous-good，Registry 离线时也能恢复。
- 提供 L2/L4 deployment profile，强制组合 `product + containers + ota`，而不是依赖工程师手工遗漏/添加 feature。

Stage 0 只保证“容器运行时和已知良好业务镜像能够启动”，复杂 OCI 灰度切换放在 Stage 2。

#### S0-WP6：Stage 0 测试和 Evidence

- QEMU 正常 A→B 和 B→A 更新；
- Bundle 下载中断；
- 写入前、写入中、写入后和重启中断电；
- 目标 Slot Kernel/Rootfs 损坏；
- Docker daemon 无法启动；
- Registry 离线且只能使用本地 previous-good；
- Persistent Data schema 迁移失败并回退旧 Slot；
- 磁盘不足和 GC 不得破坏 previous-good；
- Bootloader/Boot State 损坏时进入定义的 Recovery 路径；
- Boot Confirm 超时；
- keyring、compatible 和 digest 错误；
- 重复安装同一 Bundle；
- Persistent Data 不丢失；
- previous-good 能恢复一个已知良好 Docker 服务。
- 每个真实 Machine 单独生成 Stage 0 兼容、启动和回退证据。

### 4.7 Stage 0 Gate

Stage 0 完成必须同时满足：

```text
签名 Bundle 可安装
  + 实际进入目标 Slot
  + 失败可自动回到 previous-good
  + 数据分区不丢失
  + Docker runtime 可恢复
  + Boot Confirm 独立运行
  + 重启前没有 terminal success
```

Stage 0 结束时仍不要求连接真实 hawkBit，也不要求更新 L4 MCU。

## 5. Stage 1：Vehicle Update Control

Stage 1 将 `aura-ota-agent` 从多模式原型改造成单域控 UCM Facade。

### 5.1 部署定位

- UCM Core、Journal、RAUC Adapter 和 Boot Resume 作为 Native systemd 服务；
- 不把核心 Agent 仅作为 Docker 容器运行；
- hawkBit DDI Adapter 可与 UCM Core 同进程起步，但接口需可拆分；
- L2/L4 业务 Docker 挂掉时 UCM 仍必须工作。

### 5.2 工作包

#### S1-WP0：立即安全止血

- 轮换 Git 历史中出现的 token；
- 默认 URL 改为 HTTPS；
- 禁止生产 `insecure_tls`；
- DDI 使用 per-device mTLS；
- DDI 绝对链接执行 same-origin/allowlist；
- 无签名、无 hash、无 keyring 和无 HMAC 时 fail closed。

#### S1-WP1：Action Journal 与 Outbox

- 使用 SQLite WAL 或等效持久存储；
- 状态覆盖 received、verified、installing、rebooting、confirming、committed 和 rollback；
- Action 幂等、重复 Poll、Cancel 和过期策略；
- Feedback、Inventory 和 Evidence 使用 durable outbox；
- 断网恢复后按 sequence 补报。

#### S1-WP2：RAUC D-Bus Adapter

- 替代当前直接 `fw_setenv` 的系统更新路径；
- 查询 Slot、operation、progress 和 result；
- 重启前只发送 proceeding；
- 重启后从 Journal 恢复并等待 Boot Confirm；
- mark-good 后才进入 committed。

#### S1-WP3：Signed Unified Release Manifest

- strict schema 和 unknown-field rejection；
- Manifest 独立签名和过期时间；
- release ID、车型、硬件、BSP、Bootloader 和当前版本检查；
- 制品 digest、依赖和 rollback plan；
- L2/L4 Docker image digest 与系统版本兼容关系。

#### S1-WP4：车辆条件与 Consent

- 驻车、车速、档位、SOC、低压电源、温度、磁盘和网络；
- L2 数据服务更新不得破坏正在写入的采集文件；
- L4 更新必须确认自动驾驶未激活；
- Consent 消息绑定 action/release/nonce，不得超时自动批准；
- 条件不可读时安全关键更新 fail closed。

#### S1-WP5：Inventory 和 Evidence

- 上报 Bootloader、BSP、Rootfs Slot、Docker runtime；
- 上报 L2/L4 OCI image digest；
- 上报模型、地图、标定和 MCU 版本；
- 保存签名验证、前置条件、安装、启动、健康和回滚证据；
- 所有记录关联 action ID、release ID 和 vehicle ID。

### 5.3 Stage 1 Gate

- hawkBit assignment 能驱动一个签名 RAUC Bundle；
- Agent 被 kill 或整机重启后事务可恢复；
- 离线状态最终补报；
- mTLS、签名、Manifest 和配置均 fail closed；
- terminal success 只在 post-boot committed 后发送；
- L2/L4 Docker 服务失败不会破坏系统 OTA 恢复能力。

## 6. Stage 2：OCI Application Update

Stage 2 正式处理当前 L2/L4 Docker 业务栈。

### 6.1 OCI 发布模型

```text
hawkBit Distribution Set
  -> Unified Release Manifest
  -> immutable OCI digest
  -> signature verification
  -> candidate container
  -> smoke/shadow check
  -> controlled activation
  -> functional health and soak
  -> commit or previous-good rollback
```

### 6.2 L2 Docker 更新

- 采集、编码、记录和上传服务按功能组更新；
- 更新前执行文件 flush、MCAP close 和 recording checkpoint；
- 数据 volume 不随容器删除；
- 新容器必须验证传感器输入、时间戳、写盘和上传队列；
- 回滚后继续识别原数据目录和上传断点；
- UI 和非关键工具可独立灰度，不与采集核心形成不必要原子组。

### 6.3 L4 Docker 更新

- 感知、定位、规划和控制相关容器定义明确依赖 DAG；
- 镜像与 CUDA/TensorRT、ROS 2、DDS、驱动和系统 ABI 建立兼容矩阵；
- 先进行离线 smoke，再进行 shadow/canary；
- 控制输出在验证阶段不得进入实际执行链；
- previous-good image、启动 manifest、模型和标定必须成套保留；
- 更新失败进入禁止自动驾驶或 MRM，而不是仅重启容器；
- Safety Gateway/Safety MCU 仍独立于 Docker 栈。

### 6.4 OCI Manager 必须能力

- digest pin 和签名 fail closed；
- registry authentication 和 CA；
- 磁盘预算按镜像实际大小计算；
- candidate/active/previous 三态；
- 原子启动 manifest；
- per-container capability、device、volume、network 和 resource policy；
- module-specific health contract；
- 跨重启 rollback window；
- image GC 不得删除 previous-good；
- Docker daemon 失败时由 Native Supervisor 恢复。

### 6.5 Stage 2 Gate

- L2 采集容器升级和回滚不丢数据；
- L4 候选容器不能绕过 Safety Gateway 输出控制；
- previous-good image 在 soak/commit 前始终存在；
- 系统 Bundle 与 OCI image 兼容性不匹配时拒绝激活；
- Docker daemon 故障可由 Stage 0/1 Native 服务诊断和恢复。

L2 纯数采可以在 Stage 2 Gate 完成后进入封闭小规模试点；L4 此时仍不能进入真实无人驾驶运营。

## 7. Stage 3：Multi-ECU 与 L4 Safety

### 7.1 目标架构

- 建立 Vehicle UCM Master；
- HPC 作为 UCM Subordinate，管理 RAUC、OCI 和模型；
- Safety MCU、网关和传感器 ECU 提供独立 Subordinate/Updater；
- Release Manifest 描述 prepare、install、activate、confirm 和 rollback 顺序；
- Safety MCU 对更新模式和重新进入 L4 提供独立许可。

### 7.2 工作包

- 完成真实 UDS/DoIP/AURIX 更新，不使用 mock；
- ECU 硬件、Bootloader、软件和标定兼容检查；
- Safety MCU 双 Bank/Recovery；
- 多 ECU 原子组和 partial failure 处理；
- 自动驾驶退出、车辆停稳和更新模式；
- L4 服务重新激活前执行系统、容器、模型、传感器和控制链健康证明；
- 失败时确定性禁止 L4、降级或 MRM；
- SIL/HIL/实车断电、通信中断、版本错配和 MCU 失败注入。

### 7.3 Stage 3 Gate

- 任一安全关键 ECU 更新失败都不会导致无控制输出；
- 版本不一致时禁止进入 L4；
- Safety MCU 可否决更新或 L4 再激活；
- 所有 Subordinate 结果被 Vehicle UCM Master 持久汇总；
- 故障注入结果与 Safety Concept/MRM 一致。

## 8. Stage 4：量产运维与合规闭环

### 8.1 发布与供应链

- 支持上游 hawkBit 基线和持续同步 SLA；
- HSM 离线/在线密钥角色、轮换和吊销；
- SBOM、VEX、provenance 和不可变制品；
- Release Board、职责分离和审批；
- Uptane/TUF-equivalent 元数据；
- 生产 Secure/Measured Boot 资格验证。

### 8.2 车队运行

- 多租户、OIDC、MFA 和最小权限；
- PostgreSQL/Object Storage HA、备份和恢复；
- DDI、Management 和 Artifact ingress 隔离；
- 分组灰度、暂停、失败阈值和紧急停止；
- 车端 Outbox 与云端 Action History 对账；
- 证书过期、吊销、车辆离线和长期未更新治理。

### 8.3 合规证据

- GB 44496 软件升级管理与车辆技术证据；
- GB 44495 网络安全技术证据；
- GB/T 47325 OTA 安全测试；
- ISO 24089 SUMS 工程证据；
- 准入、OTA 备案、召回和生产一致性；
- 长期安装记录、失败原因、车辆适用范围和召回闭环。

### 8.4 Stage 4 Gate

- 发布、安装、回滚和召回证据可由 release ID 贯通；
- 大规模灰度和紧急停止演练通过；
- 密钥丢失、证书吊销、后端故障和对象存储恢复演练通过；
- L2/L4 对应 release gates 全部关闭后才允许量产发布。

## 9. 分产品准入路线

### 9.1 L2 数采

```text
Stage 0
  -> Stage 1
  -> Stage 2 L2 Data Container Gate
  -> Raspberry Pi/Jetson 实机
  -> Stage 4 L2 Production Gate
```

L2 数采不需要等待完整 L4 Stage 3，但必须完成系统 A/B、Native UCM、Docker previous-good 和数据不丢失。

### 9.2 L4 智驾

```text
Stage 0
  -> Stage 1
  -> Stage 2 L4 Container Shadow Gate
  -> Stage 3 Multi-ECU/Safety Gate
  -> Stage 4 L4 Production Gate
```

Docker 化 L4 算法完成更新和回滚，并不等于 L4 OTA 完成；只有 Safety MCU、MRM、多 ECU 和全车健康确认闭环后，才允许真实 L4 再激活。

## 10. 当前 40 GiB 环境的执行方式

### WSL2 主机零侵入原则

Stage 0 的 A/B、RAUC、Bootloader 和 Docker Bootstrap 都是**目标车端镜像设计**，不是给当前 WSL2 主机安装这些能力。当前 WSL2 只能作为源码、配置和轻量测试环境。

本地明确禁止：

- 对 WSL2 虚拟磁盘执行 `parted`、`fdisk`、`mkfs` 或重新分区；
- 将 RAUC 配置安装到 WSL2 的 `/etc/rauc`；
- 在 WSL2 主机执行 `rauc install`；
- 修改 WSL2 `/boot`、EFI、GRUB、U-Boot 或 Bootloader 环境；
- 执行 `fw_setenv`、`efibootmgr` 或修改主机启动项；
- 挂载真实 Windows/WSL 块设备进行 A/B 实验；
- 修改当前 WSL2 Docker daemon、`/var/lib/docker` 或现有容器；
- 在当前 40 GiB 预算下拉取 L2/L4 大型镜像或启动完整 Yocto OTA 构建；
- 将开发或生产私钥写入 Git、系统目录或普通构建缓存。

本地允许的安全形式：

| 能力 | WSL2 中的安全实现形式 |
|---|---|
| A/B | 只编写 WIC/分区描述；实际分区存在于 QEMU 磁盘镜像或远程测试板 |
| RAUC Bundle | 只编写 Recipe、Manifest 和小型假 Bundle 测试；完整 Bundle 在远程 Builder 生成 |
| Bootloader | 只定义 Boot Contract 和模拟状态；真实切换只在 QEMU/测试板执行 |
| Boot Confirm | 使用临时目录、Fake RAUC 和 mock systemd 状态做单元测试 |
| previous-good | 保存于仓库测试 fixture 或 `/tmp` 临时 SQLite，不写系统 Slot |
| Docker Bootstrap | 只编写 signed runtime manifest、Runtime Adapter 和 Fake Runtime 测试，不操作主机 Docker |

建议所有轻量输出限制在：

```text
/home/my/autodrive/my-meta-ros/.work/ota-lab/   # 小型、可删除、不得存放大镜像
/tmp/my-autodrive-ota/                          # 临时单元测试数据
```

真实 WIC、`.raucb`、Rootfs、Docker 镜像和 QEMU 磁盘统一由远程 Builder 或明确挂载的外置盘生成，禁止通过 `MY_AUTODRIVE_ALLOW_OVERSIZE_BUILD=YES` 绕过当前系统盘保护。

### 本地可做

- KAS compose 和 BitBake parse；
- RAUC/UCM 配方和 schema 编写；
- Fake RAUC、Journal、Outbox 和 DDI 单元测试；
- Unified Release Manifest 小文件签名测试；
- Docker manifest、健康 contract 和权限策略静态验证；
- 文档、ADR、合规矩阵和 Evidence Template。

### 必须远程 Builder/外置盘

- Scarthgap/Jazzy OTA 镜像构建；
- WIC A/B 制品；
- RAUC Bundle 构建；
- QEMU A/B 启动和断电测试；
- L2/L4 Docker 镜像构建和加载；
- Jetson/Raspberry Pi/Qualcomm BSP 构建；
- Autoware、CUDA/TensorRT 和 HIL 制品。

## 11. 下一步执行顺序

建议马上开始的不是 hawkBit UI 或 MCU 更新，而是：

1. 建立 Stage 0 ADR 和机器可读计划；
2. 固定 Scarthgap/Jazzy + meta-rauc commit；
3. 决定短期 Docker/Moby 兼容实现并建立 Runtime Adapter contract；
4. 创建 OTA packagegroup、RAUC config 和开发 keyring 配方；
5. 创建 QEMU A/B WIC 和 Bundle Recipe；
6. 创建独立 Boot Confirm；
7. 在本地完成 parse，在远程 CI 完成首次 A/B 构建；
8. 通过正常更新和首启失败回退后，再改造 `aura-ota-agent` Stage 1；
9. Stage 1 稳定后接入当前 L2/L4 Docker 服务切换。

## 12. 关联文档

- `docs/ota-hawkbit-assessment.md`
- `docs/aura-ota-agent-gap-analysis.md`
- `docs/rauc-ucm-ota-architecture.md`
- `config/ota-stack.yaml`
- `config/ota-stage-plan.yaml`
