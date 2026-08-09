# aura-ota-agent、zota-cli 与 mcu-updater 联合分析

## 1. 结论

截至 **2026-08-09**，三个实际仓库已经形成可运行的车端 OTA 原型链路，但当前职责发生了明显重叠：

```text
zota-cli
  -> aura-ota-agent/pkg/oneshot
  -> mcu-updater/pkg/aurix

aura-ota-agent
  -> hawkBit DDI
  -> Docker / Archive / SWUpdate / Self-upgrade / MCU handlers
  -> mcu-updater/pkg/aurix
```

这意味着 `zota-cli` 不是单纯的运维客户端，而是能够启动第二个 DDI Poller、绕过 hawkBit 执行本地 Manifest、直接切换容器、回滚归档和刷写 MCU 的第二套更新执行入口。

目标架构必须收敛为：

> **`aura-ota-agent` 是车上唯一的更新事务所有者；`zota-cli` 是经本地认证 IPC 调用 UCM 的运维客户端；`mcu-updater` 是无云端权限、无发布决策权的受控 ECU 执行器。**

产线证书签发、USB Provisioning、Fleet Registry 写入和 EOL 任意命令检查不应随量产车端 CLI 一起部署，应拆分为工厂工具包。

当前 `/home/my/autodrive/zeol` 已具备独立 L2/L4 EOL Pipeline、ZOTA Provisioning/Readiness、Web UI 和报告能力。EOL 应统一归 ZEOL，`zota-cli eol` 和 Agent `diag.eol` 的去留、兼容接口与迁移方案见 `docs/zeol-zota-eol-boundary.md`。

## 2. 审计基线与限制

| 仓库 | Commit / 状态 | 当前角色判断 |
|---|---|---|
| `/home/my/autodrive/aura-ota-agent` | `e6f240aa4520bda67ab81a21685d883bde86b4f0`，工作区干净 | 多制品 OTA Agent 原型，应演进为 UCM Facade |
| `/home/my/autodrive/zota-cli` | `88fa61cbf9f6e326f209399efe8ca3ca0930d637`，工作区干净 | 同时包含运维、更新执行、MCU、证书、Provisioning 和 EOL 能力，边界过宽 |
| `/home/my/autodrive/mcu-updater` | `a964a34651067430a4e8503d3657b12d0a19388c`，存在用户未提交改动 | AURIX CommonIf UDP 刷写库和独立 CLI 原型 |

本次只做静态代码审计和轻量测试，不连接车辆，不调用 Docker daemon，不运行真实刷写，不修改外部三个仓库，也不安装依赖或生成 Yocto/RAUC 大型制品。

`mcu-updater` 的结论基于当前工作树；其未提交改动已经改变真实编程命令的重试与超时语义，后续提交前必须保留对应测试和设计说明。

轻量验证结果：

- `mcu-updater` 的 `go test -race ./...` 通过，测试只使用 `127.0.0.1` 临时 UDP Mock，不连接车辆；
- `aura-ota-agent` 和 `zota-cli` 在 `GOPROXY=off` 下因本机缺少 YAML、Logrus、MQTT 和 Prometheus 等 module cache 未能完成全量测试；没有为此联网下载依赖；
- Agent 的 `internal/integration` 在该离线尝试中通过，CLI 的 `internal/runtime` 无测试文件；
- `my-meta-ros` 全部 YAML、合规、SDV 能力和 AUTOSAR 映射静态检查通过。

## 3. 当前真实职责

### 3.1 aura-ota-agent

当前承担：

- hawkBit DDI Poll、Deployment、Cancel 和 Feedback；
- Docker 镜像更新、安全切换和本地历史回滚；
- Manifest 顺序执行 Docker、Archive 和 systemd 类模块；
- Archive、SWUpdate、Agent/CLI 自升级；
- AURIX UDP 和 UDS MCU 路径；
- Preflight、Health、Bootstrap、MQTT Diagnostics 和 Metrics。

已有价值是多执行器框架和 hawkBit 对接骨架；主要问题是事务、信任、首启确认和权限边界没有形成量产闭环。详细缺口见 `docs/aura-ota-agent-gap-analysis.md`。

### 3.2 zota-cli

当前不仅能查询状态，还能：

| 命令类别 | 实际效果 | 目标处置 |
|---|---|---|
| `run` | 启动长期 DDI Poll Loop | 量产车端删除或禁用，DDI 只允许 UCM Service 持有 |
| `update` | 对一个或多个配置直接执行一次 DDI Poll 和更新 | 改为向 UCM 提交“立即检查”请求，不直接执行更新 |
| `apply` | 无 hawkBit Action，直接执行本地 Manifest | 生产禁用；Break-glass 也必须经 UCM、签名、审批和审计 |
| `rollback` / `archive rollback` | 直接切换 Docker 或目录备份 | 改为 UCM Rollback API，必须关联原 Release 和 Journal |
| `mcu flash` | 直接调用 AURIX 刷写库 | 生产禁用，只允许 UCM 调用受控 MCU Helper |
| `pause` / `resume` / `reload` | 修改标记或向 CLI Poller 发信号 | 改为 UCM 管理 API；不再管理第二个 Poller |
| `cert` / `provision` | Vault 签证、生成私钥、写 USB cidata | 从车端镜像拆出，成为 Factory Provisioning CLI |
| `eol` | 进程、网络、Docker、容器内命令检查 | 拆为产线 EOL Runner；车端仅保留签名测试计划的受限诊断代理 |
| `status` / `doctor` / `ping` / `version` | 状态和诊断 | 可保留，但优先读取 UCM IPC，不直接读取和修改执行器状态 |

### 3.3 mcu-updater

当前具备：

- Intel HEX checksum、扩展线性地址解析和非法记录拒绝；
- cached PFLASH 到 physical PFLASH 地址归一化；
- 重叠内容冲突拒绝、同 sector 合并和 256 字节页对齐；
- BMHD、UCB 和 PFLASH 地址检查；
- 可选 SHA-256、HMAC、Dry-run、版本读取和原始包 Debug；
- Mock MCU、Protocol 和 Flash 集成测试；
- 当前工作树已禁止真实 erase/program 命令重试，并把超时标记为可能的 unknown state。

它仍只是刷写执行器原型，不是 ECU UCM Subordinate，不能单独承担发布、车辆条件、多 ECU 编排或最终成功判断。

## 4. 当前并发与旁路问题

### 4.1 多事务所有者

当前可能并发出现：

```mermaid
flowchart LR
    HawkBit[hawkBit] --> Agent[aura-ota-agent]
    HawkBit --> CLIRun[zota-cli run]
    Operator[本地操作员] --> CLIUpdate[zota-cli update]
    Operator --> CLIApply[zota-cli apply]
    Operator --> MCUFlash[zota-cli mcu flash]

    Agent --> DockerA[Docker / Archive / MCU]
    CLIRun --> DockerB[Docker / Archive / MCU]
    CLIUpdate --> DockerC[Docker / Archive / MCU]
    CLIApply --> DockerD[Docker / Archive]
    MCUFlash --> MCU[AURIX MCU]
```

`zota-cli run` 的 flock 只保护同一 `data_dir` 下的 `zota-cli-run.pid`，`aura-ota-agent` 不获取该锁；Agent 的 preflight lock 是进程内 mutex，也不能约束 CLI 或另一个进程。

风险包括：

- 同一 hawkBit Target 被两个 Poller 同时消费；
- 容器切换与系统更新、归档更新或 MCU 刷写并行；
- 两个进程使用不同本地状态判断 current/previous；
- 一个执行入口回滚时另一个入口仍继续上报成功；
- 本地 `apply` 和 MCU 直刷完全绕过 Campaign、车辆条件和证据链。

### 4.2 统一互斥要求

目标系统必须同时具备：

1. **全车更新租约**：由 UCM 持有，记录在持久 Journal，不是进程内 mutex；
2. **Component Lease**：Rootfs、OCI、Content、MCU 分别有执行器锁；
3. **Release 身份**：所有安装、回滚和人工操作都绑定 `vehicle_id`、`action_id`、`release_id`；
4. **幂等恢复**：重启后根据 Journal 恢复，不能因为锁文件消失而创建第二个事务；
5. **Break-glass**：必须进入维护模式，要求实体在场、双人审批、短期凭据和不可变审计。

## 5. 目标职责与调用链

```mermaid
flowchart TB
    Cloud[hawkBit<br/>Campaign / Assignment] --> DDI[DDI Adapter<br/>mTLS / Same-origin]
    DDI --> UCM[aura-ota-agent<br/>Vehicle Update Manager / UCM Facade]
    Operator[zota-cli<br/>Operator Client] --> IPC[Authenticated Local IPC]
    IPC --> UCM

    UCM --> Journal[Transaction Journal / Evidence Outbox]
    UCM --> Policy[Vehicle Conditions / Consent / Dependency Planner]
    UCM --> RAUC[RAUC Adapter<br/>Rootfs A/B]
    UCM --> OCI[OCI Runtime Adapter<br/>Docker first]
    UCM --> Content[Content Adapter<br/>Model / Map / Calibration]
    UCM --> MCUService[MCU Update Gateway]
    MCUService --> MCUHelper[mcu-updater<br/>Privileged Helper / Library]
    MCUHelper --> SafetyMCU[AURIX / UDS / DoIP ECU]

    Factory[zota-factory-cli<br/>Provisioning / Cert / EOL] --> FactorySystems[Vault / MES / EOL Station]
```

### 5.1 aura-ota-agent 保留和新增

保留：

- hawkBit DDI Adapter；
- 多制品 Handler 的适配思想；
- 容器、Archive、AURIX Library 接入和基础健康检查代码；
- Status、Metrics 和 Inventory 的已有骨架。

新增或重构：

- SQLite/等价持久 Action Journal；
- Durable Feedback/Evidence Outbox；
- 签名且 strict 的 Unified Release Manifest；
- 全车 Update Lease 和 Component Lease；
- RAUC D-Bus Adapter；
- OCI、Content、MCU 的受控 Installer 接口；
- 车辆条件、Consent、Dependency DAG 和 rollback plan；
- Agent 重启、主机重启和网络离线后的幂等恢复；
- 独立 Boot/Functional Health Supervisor 的确认输入。

### 5.2 zota-cli 保留、拆分和降权

量产车端保留：

- `status`、`doctor`、`inventory`、`events`、`version`；
- `check`、`pause`、`resume`、`rollback` 等经 UCM IPC 的请求型命令；
- 默认只读权限，变更命令要求独立授权角色。

量产车端禁用：

- 第二个 DDI Poller；
- 无签名本地 Manifest 执行；
- 直接访问 Docker Socket、归档目标目录和 MCU UDP；
- CLI 二进制自替换；
- Vault Root/Provisioner Token、私钥签发和 USB `dd`；
- 任意 EOL shell 或 `docker exec` 测试。

拆分建议：

- `zota-cli`：车端 UCM 运维客户端；
- `zota-factory-cli`：证书、Provisioning、Fleet Registry 和 EOL；
- `zota-breakglass`：默认不安装，仅维护介质提供，必须有受控审批与审计。

### 5.3 mcu-updater 保留和降权

保留：

- HEX 解析和地址归一化；
- segment validation；
- CommonIf 编解码；
- Mock MCU 和无硬件测试；
- AURIX 版本查询和进度回调。

目标限制：

- 不连接 hawkBit，不解析 Campaign，不决定车辆是否允许更新；
- 不接受无签名或无 immutable digest 的固件；
- 默认 strict，UCB/BMHD 危险能力只允许专用工厂/恢复角色；
- 只接受 UCM 生成的短期、单 ECU、单 Release 执行授权；
- 固定 ECU allowlist、源接口和目标地址，禁止任意网络目标；
- 独立 systemd sandbox、最小网络与文件权限；
- 返回结构化 `prepared/erasing/programming/unknown/verifying/activated/confirmed/failed` 状态和证据。

## 6. P0 缺口

### P0-1：唯一事务所有者尚未建立

Agent、`zota-cli run`、`zota-cli update`、`apply`、Rollback 和 MCU Flash 都能直接执行更新。量产前必须先阻断旁路，而不是只增加更多锁。

### P0-2：本地 apply 和直接回滚绕过发布控制

`zota-cli apply` 无 hawkBit Action，也不要求独立 Manifest 签名；Docker/Archive 回滚直接依据本地历史，不关联统一 Release、依赖关系和整车兼容性。

### P0-3：自升级信任和恢复 fail-open

CLI Self-upgrade 在缺少 expected SHA-256 时继续安装；备份失败时仍继续替换；下载只校验可选 hash，没有 OEM 非对称签名、版本反回滚、启动自检和自动恢复确认。

### P0-4：MCU 默认和成功语义不安全

- `mcu-updater flash` 当前默认 `strict=false`，会设置 `SkipValidation=true`；
- SHA-256 和 HMAC 都是可选项，HMAC 也不等同 OEM 非对称固件签名；
- Program Data payload 使用 `verify option: 0`，没有逐页 readback；
- End-of-Programming 回复后即返回成功，没有完整镜像 CRC/hash readback；
- Agent AURIX 路径没有刷后 `ReadVersion`、MCU reboot、运行态、DTC 或 bank 确认；
- 无双 Bank/Recovery/rollback，通信超时时真实 Flash 状态可能 unknown；
- CommonIf 只有 XOR CRC，没有 sequence、nonce、请求去重和 ECU 身份认证。

当前工作树禁止真实编程命令重试是合理止血，但量产方案仍需要协议级幂等、状态查询或安全恢复机制。

### P0-5：Agent 对 MCU 制品仍可 fail-open

Agent 只有在 hawkBit Artifact 提供 SHA-256 时才校验；无 SHA-256 时记录 Warning 后继续刷写，也没有把签名/HMAC输入传给 `mcu-updater` Library。

### P0-6：Factory 和车端权限混装

`zota-cli cert/provision` 能接触 Vault Token、设备私钥、Fleet Registry 和目标块设备；默认示例包含 HTTP 和明文 Token。Vault Token 被放入 `curl` 参数，可能暴露给本机进程观察者；Provisioning Dry-run 会打印包含 Bootstrap Token 或证书材料的 cloud-init。

### P0-7：EOL Runner 存在命令执行面

EOL `process` fallback 使用 `sh -c` 拼接配置参数，存在 shell 注入风险；`docker_exec` 可执行测试计划提供的容器内命令。这类能力只能运行于受控产线站，不应进入量产车端通用 CLI。

## 7. P1/P2 缺口

### P1：进入 L2 封闭车队前

- 定义 UCM Unix Socket/gRPC API、peer credential、RBAC 和审计；
- 将 CLI 所有变更操作改为请求 UCM；
- Docker 更新形成 candidate/active/previous 三态和跨重启 rollback window；
- 配置、状态、PID、Pause Marker 和私钥目录统一 owner/mode；
- Container、Archive 和 Self-upgrade 不再各自维护割裂的成功语义；
- Factory Registry 并发写入采用锁、原子替换和服务端 Source of Truth；
- URL、Redirect 和 Credential forwarding 全部使用 allowlist/same-origin；
- 给 Installer Adapter 增加超时、取消、幂等和 unknown-state 契约。

### P2：L4 与多 ECU

- Vehicle UCM Master 与 Domain/ECU Subordinate；
- ECU 身份认证、安全访问和固件签名验证；
- Safety MCU 双 Bank、Recovery Bootloader 和可信版本读取；
- 多 ECU prepare/install/activate/confirm/rollback DAG；
- Safety MCU 对更新模式和 L4 再激活的独立许可；
- 模型、标定、控制软件和 MCU 的兼容原子组；
- SIL/HIL/实车断电、UDP 丢包、响应丢失、版本错配和 partial failure 注入。

## 8. Stage 0–4 实际仓库落点

| Stage | my-meta-ros | aura-ota-agent | zota-cli | mcu-updater |
|---|---|---|---|---|
| Stage 0 | A/B WIC、RAUC Bundle、Bootloader Contract、Boot Confirm、previous-good、Docker Bootstrap | 只定义与 Boot Confirm/Bootstrap 的最小接口，不承担 A/B 实现 | 仅提供只读状态原型，不参与安装 | 不进入 Stage 0 |
| Stage 1 | 将 UCM、RAUC Adapter、Health Service 编入 Native Rootfs | 建立唯一事务所有者、mTLS、Manifest、Journal、Outbox、RAUC D-Bus | 移除第二 Poller和直接执行，改为认证 IPC Client | 仅冻结执行器接口，不开放生产 Flash |
| Stage 2 | Docker/Moby 兼容、OCI Runtime Policy、Native Supervisor | OCI Adapter、candidate/active/previous、L2/L4 Health Contract | Rollback/Pause/Resume 通过 UCM API | 不进入应用更新事务 |
| Stage 3 | ECU 网络隔离、Safety Supervisor、HIL 配置 | Vehicle UCM Master、多 ECU DAG、MRM 联动 | 仅展示 ECU 状态和提交授权请求 | 实现受控 Helper、签名、strict、verify、confirm、unknown-state 和 recovery |
| Stage 4 | 安全基线、SBOM、Evidence 和产品准入 | SUMS Evidence、召回、车队状态 | Factory CLI 与 Vehicle CLI 分包、RBAC | ECU 供应链、HSM、公钥轮换、量产故障证据 |

## 9. 最小改造顺序

### 第一步：立即止血，不改变现有业务部署

1. 规定生产车只能运行 `aura-ota-agent` 的一个 DDI Poller；
2. 在生产构建中禁用 `zota-cli run/apply/mcu flash/archive rollback`；
3. 所有无签名、无 digest、无车辆条件的更新 fail closed；
4. `mcu-updater flash` 默认 strict，危险绕过移入专用 Break-glass 构建；
5. 轮换仓库中曾出现的 Token，移除示例明文凭据；
6. 把 `cert/provision/eol` 从车端安装包清单移出。

### 第二步：先做无硬件 UCM Demo

在当前 40 GiB WSL2 中只实现：

```text
fake hawkBit action
  -> aura UCM transaction API
  -> signed tiny release manifest
  -> SQLite journal and outbox
  -> fake RAUC / fake Docker / fake MCU adapters
  -> kill and restart recovery
  -> committed or rolled-back evidence
  -> zota-cli status/rollback through Unix socket
```

该 Demo 不需要安装 RAUC、启动 Docker、创建 A/B 分区或下载 Yocto 镜像，不会污染当前 WSL2 主机。

### 第三步：QEMU/远程 Builder 验证 Stage 0

- `my-meta-ros` 生成 QEMU ARM64 A/B 镜像和签名开发 Bundle；
- 远程 Builder 或外置盘保存 downloads、sstate、tmp 和镜像；
- QEMU 验证断电、坏 Slot、Boot Confirm、mark-good 和 previous-good；
- Docker Bootstrap 先用 fake runtime，后验证真实 Docker/Moby 兼容层。

### 第四步：L2 Docker 小闭环

- aura OCI Adapter 接管当前 L2 Docker 服务；
- CLI 只提交操作请求；
- 验证采集文件关闭、数据卷保留、上传断点和 previous-good 回滚；
- 通过后再进入有限开发车，而不是直接量产车队。

### 第五步：MCU 和 L4

- 先补协议和 Bootloader 能力，再开放远程 MCU 更新；
- 先 Mock/SIL，再 HIL，最后实车断电和网络故障注入；
- L4 必须完成 Safety MCU veto、MRM、整车兼容和多 ECU 事务后才可启用。

## 10. 验收门禁

### Gate A：职责收敛

- 车上只有一个 DDI Poller；
- 除 UCM 外没有进程能直接执行生产更新；
- CLI 的变更请求全部产生 action/release/operator evidence；
- Factory 工具不在车端量产镜像中。

### Gate B：L2 OTA

- Agent/主机重启后事务确定性恢复；
- Docker 回滚不丢数采数据；
- previous-good 在 commit 前不会被 GC；
- 无签名、无 digest、条件未知时拒绝更新；
- hawkBit success 只在功能健康和 commit 后发送。

### Gate C：L4/MCU OTA

- 固件签名、ECU 身份和 strict validation 强制启用；
- 刷写后能证明目标 Bank、版本、完整性、运行状态和 DTC；
- unknown-state 不会被错误报告为 success；
- 安全关键 ECU 失败时禁止 L4 或进入确定性 MRM；
- 多 ECU Release 可以恢复或形成可审计的受控降级状态。

## 11. 直接代码依据

本次关键判断对应以下代码位置：

- `zota-cli/internal/cli/run.go`：启动长期 DDI Poller；
- `zota-cli/internal/runtime/pidfile.go`：锁仅覆盖 `zota-cli run`；
- `zota-cli/internal/cli/update.go`：直接执行一次 DDI 更新；
- `zota-cli/internal/cli/apply.go`：无 hawkBit 本地 Manifest 执行；
- `zota-cli/internal/cli/rollback.go`：直接回滚 primary Docker Container；
- `zota-cli/internal/cli/archive_rollback.go`：直接恢复 Archive Backup；
- `zota-cli/internal/cli/mcu.go`：直接调用 AURIX Library；
- `zota-cli/internal/selfupgrade/selfupgrade.go`：可选 hash、backup failure 继续；
- `zota-cli/internal/cli/cert.go`：Vault Token、证书和私钥落盘；
- `zota-cli/internal/provision/provision.go`：cloud-init 和块设备 `dd`；
- `zota-cli/internal/eol/eol.go`：shell fallback 和 `docker exec`；
- `aura-ota-agent/internal/mcu/aurix.go`：Agent 只传地址、超时和进度；
- `aura-ota-agent/internal/updater/handler.go`：缺失 SHA-256 时仍继续 MCU Flash；
- `mcu-updater/cmd/mcu-updater/main.go`：独立 Flash CLI 默认非 strict；
- `mcu-updater/pkg/aurix/flasher.go`：可选文件认证、no-verify page program 和 End-of-Programming 成功语义；
- `mcu-updater/pkg/aurix/protocol.go`：XOR CRC、无事务序列和 timeout unknown-state。

## 12. 关联文档

- `docs/ota-hawkbit-assessment.md`：hawkBit/Fork 控制面审计；
- `docs/aura-ota-agent-gap-analysis.md`：Agent 单仓详细缺口；
- `docs/rauc-ucm-ota-architecture.md`：RAUC/UCM 目标状态机；
- `docs/ota-staged-implementation-plan.md`：L2/L4 Stage 0–4 实施计划；
- `docs/zeol-zota-eol-boundary.md`：ZEOL 与车端 CLI/Agent 的 EOL、Provisioning 和诊断边界；
- `config/ota-stage-plan.yaml`：机器可读阶段和仓库落点。
