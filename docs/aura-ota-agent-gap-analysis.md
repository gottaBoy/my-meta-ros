# aura-ota-agent 车端 OTA 差距分析

## 1. 结论

截至 **2026-08-08**，`/home/my/autodrive/aura-ota-agent` 已经具备 hawkBit DDI、多制品处理、容器切换、归档更新、SWUpdate、自升级、MCU、预检查、健康检查和 MQTT 诊断等较完整的原型骨架，但当前仍应定位为：

> **实验室/开发车可验证的多模式 OTA Agent，尚不是可直接用于 L2 量产车队或 L4 域控的汽车级 Vehicle Update Manager。**

当前最有价值的部分是“执行器适配框架已经形成”；最缺的是“可信身份、统一签名清单、持久事务、A/B 首启确认、多 ECU 安全编排和合规证据闭环”。

配套的目标 RAUC/UCM 分层、状态机、接口和最小 Demo 见 `docs/rauc-ucm-ota-architecture.md`。`aura-ota-agent`、`zota-cli` 和 `mcu-updater` 的真实调用关系、并发旁路、职责拆分与 Stage 落点见 `docs/vehicle-ota-service-integration-analysis.md`。

目标组合应明确为：

```text
hawkBit Target / Campaign / Rollout
        -> DDI Client with per-device mTLS
        -> Vehicle Update Manager / AUTOSAR UCM Facade
        -> signed Unified Release Manifest
        -> precondition and dependency planner
        -> RAUC or production-qualified SWUpdate system installer
        -> OCI application manager
        -> model / map / calibration manager
        -> safety MCU updater
        -> boot and functional-health confirmation
        -> durable feedback and evidence outbox
```

hawkBit 继续负责“给谁、何时、按什么批次发布”；`aura-ota-agent` 应演进为车端“是否允许、按什么顺序安装、如何确认、失败后如何恢复”的执行与策略中心。

## 2. 本次审计对象与方法

| 项目 | 结果 |
|---|---|
| 仓库 | `/home/my/autodrive/aura-ota-agent` |
| 分支 | `master` |
| commit | `e6f240aa4520bda67ab81a21685d883bde86b4f0` |
| commit 日期 | 2026-08-07 |
| 工作区状态 | 干净，与 `origin/master` 对齐 |
| 仓库大小 | 约 46 MiB |
| 方法 | 只读静态审计、Git 历史检索、离线测试尝试 |
| 限制 | 未下载依赖、未连接车辆、未执行 Docker/SWUpdate/MCU 实机测试 |

离线执行 `GOPROXY=off go test ./...` 时，本地 Go module 缓存不完整，除少量不依赖外部模块的包外无法完成测试。本次遵守 WSL2 40 GiB 预算，没有联网下载依赖，也没有进行大型构建。因此下述判断是代码和配置审计结论，不是实车验证或合规认证结论。

## 3. 已具备的能力

| 模块 | 已有能力 | 当前成熟度判断 |
|---|---|---|
| hawkBit DDI | Poll、deployment、cancel、feedback、configData | 原型可用，传输与持久反馈未闭环 |
| OCI 容器 | pull、smoke test、safe switch、健康检查、rollback | 可做开发车 Demo，事务和权限需加固 |
| Archive | 下载、SHA-256、备份槽、staging、原子目录切换 | 原型可用，签名与解包安全不完整 |
| Manifest | 顺序编排 docker/archive/systemd_service | 格式原型，尚不是可信 Unified Release Manifest |
| SWUpdate | `.swu` 下载、PKCS#7、standby 安装、重启 | 仅骨架，A/B 激活与首启确认不闭环 |
| Self-upgrade | 二进制替换、backup、systemd OnFailure revert | 原型可用，成功确认和签名仍不足 |
| MCU | UDS 流程骨架、AURIX UDP 适配入口 | UDS 是 mock；AURIX 已完成静态联合审计，但仍缺签名强制、刷后确认、Recovery 和实机验证 |
| Preflight | 磁盘、电量、车辆状态、进程冗余、互斥锁 | 框架存在，多处 fail-open |
| Health | 容器、ROS topic/service、磁盘 | 缺车辆功能健康、soak 和独立确认者 |
| Bootstrap | 证书签发/续期、token 删除、Vault/Proxy 模式 | 证书尚未接入 DDI mTLS，生命周期未闭环 |
| Diagnostics | MQTT 命令、HMAC、白名单、限频 | 默认通道不安全，不可直接开放到生产网络 |
| Observability | Prometheus 指标、MQTT 状态 | 缺认证、持久事件、证据关联和隐私策略 |

## 4. P0：立即阻断量产的缺口

### P0-1：示例和测试配置包含疑似真实凭据

以下 token 已进入 Git 历史：

- `configs/config.example.yaml:11`；
- `configs/test-local.yaml:17`；
- `configs/test-cloud.yaml:20`。

同时 `configs/vehicle.yaml` 包含真实格式的 VIN、车牌、车型和车辆尺寸信息。必须：

1. 立即轮换所有已提交 token；
2. 将示例值替换为明显无效的占位符；
3. 对 Git 历史、CI 日志、制品和部署机做泄露范围检查；
4. 将真实车辆配置迁移到受控 inventory/secret 系统；
5. 增加 secret scanning 和提交门禁。

### P0-2：DDI 传输和设备身份没有形成可信链

`configs/config.example.yaml` 默认使用 HTTP；`internal/ddi/client.go` 只配置 `InsecureSkipVerify`，没有加载 Bootstrap 生成的设备证书、私钥和 CA。因此目前“证书已签发”不等于“hawkBit DDI 已使用每设备 mTLS”。

另外，`deploymentBase` 和 `cancelAction` 的绝对 `href` 会直接附加 TargetToken/GatewayToken 后访问，未校验 scheme、host、port 与配置的 ZOTA origin 一致。被污染的 DDI 响应可能导致凭据发送到非预期主机。

必须补齐：

- 生产配置强制 HTTPS，禁止 `insecure_tls`；
- DDI transport 加载 per-device cert/key 和受控 CA bundle；
- 证书续期后原子热切换 transport，或安全重建 client；
- 所有带认证的链接执行 same-origin/allowlist 校验；
- 禁止自动把认证头带到跨域重定向；
- 设备身份、VIN/controller ID、证书 SAN 和 hawkBit Target 建立可审计绑定。

### P0-3：制品信任策略是 fail-open

多个路径允许在 hash、签名工具或公钥缺失时继续：

- OCI 镜像未配置 cosign 或找不到 cosign binary 时跳过验证；
- SWUpdate 未配置 PKCS#7 公钥时跳过验证；
- Archive、Self-upgrade 和 Manifest 的 SHA-256 可为空；
- MCU 固件无 SHA-256 时仍继续烧写；
- Manifest 本身没有独立签名、签名者身份、过期时间和防回滚元数据。

生产模式必须 fail closed，并将“配置缺失”和“验证失败”视为不同的阻断原因。SHA-256 只能证明下载内容与元数据一致，不能证明发布者身份；还需要签名的 release manifest、密钥轮换/吊销和版本防回滚。

### P0-4：SWUpdate A/B 没有完成“安装—激活—首启确认—回滚”闭环

当前实现存在以下阻断问题：

- 分区无法识别时默认 `A` active、`B` standby，而不是拒绝更新；
- `/proc/cmdline` 的 p2/p3 判断逻辑不能可靠识别实际 slot；
- Agent 只设置 `bootcount` 和 `bootlimit`，没有证明 `boot_part`、`upgrade_available` 或等效 bootloader 状态已正确切换；
- 设置 bootloader 变量失败只告警后继续重启；
- `checkDisk()` 是空 hook；
- 重启前就向 hawkBit 发送 `closed/success`；
- `MarkBootSuccess()` 没有调用点，没有首启健康确认服务；
- 没有重启后恢复 action、识别 fallback slot 并补发最终结果的持久状态。

因此当前 SWUpdate 路径不能宣称具备汽车级 A/B 回滚。推荐优先使用 RAUC 形成明确 slot 状态机；若保留 SWUpdate，必须用板级 bootloader contract 和实机断电测试证明同等能力。

### P0-5：更新事务和 hawkBit 反馈不是持久状态机

当前主要状态只存在于进程内：

- 没有持久化 `received/downloading/verified/installing/activating/rebooting/confirming/committed/rolling-back` journal；
- Agent 重启或断电后不能确定应继续、回滚还是仅补报；
- 最终 feedback 发送失败会被忽略，没有 durable outbox；
- `ActionHistory` 只保存少量旧镜像，不是 action transaction journal；
- 同一 action 的幂等、重复 DDI、取消和过期处理未形成确定性规则；
- systemd stop/start、脚本 pin、状态保存等若干失败只记录 warning，仍可能最终成功；
- manifest 中后段失败只回滚 archive，不保证已切换的全部容器和服务一起恢复。

必须以本地 SQLite 或 fsync 的 append-only journal 实现 action 状态机，并把 hawkBit feedback、inventory 和 evidence 通过 outbox 重试，直至服务端确认。

### P0-6：驾驶员确认是占位实现

`driver_consent_required` 当前没有真正读取 HMI/MQTT/file 的批准或拒绝；等待超时后会自动继续。安全关键更新还会依据服务端布尔字段绕过 consent。

生产实现必须：

- 明确哪些更新需要用户告知、同意、延期或禁止行车；
- consent 使用带 action ID、release ID、时间戳和 nonce 的确认消息；
- 超时、通道故障和身份不明时 fail closed；
- 服务端 metadata 不能单独决定安全关键分类；
- HMI、车辆模式管理器和 Safety Supervisor 共同给出可升级许可。

### P0-7：MCU 更新能力没有达到可刷写安全 ECU 的程度

CAN UDS 路径中的 TransferData、CRC 校验、编程依赖检查和 ECU Reset 明确是 mock，不能用于真实 ECU。Post-flash check 即使失败也继续返回成功。MCU artifact 无 hash 时仍可烧写。

AURIX UDP 路径调用外部 `mcu-updater` 库，但本次未审计该库，也未验证安全访问、分区/双 bank、版本读取、编程会话、恢复和断电行为。

MCU 量产前至少需要：

- 诊断会话、安全访问、seed/key 或证书认证；
- ECU 型号、硬件版本、bootloader、当前/目标软件版本兼容性；
- 分块重试、序号、E2E CRC、编程依赖和签名验证；
- 双 bank/recovery bootloader 或明确的救援刷写路径；
- MCU 重启后重新读取版本、DTC 和运行状态；
- Safety MCU 独立许可与整车安全状态协调；
- SIL/HIL/实车断电和链路故障注入。

### P0-8：远程诊断通道默认不能安全开放

诊断 MQTT 和 CloudDrive MQTT 没有配置 TLS client、broker 认证或证书校验；示例使用 `tcp://...:1883`。诊断 HMAC 为空时仍启用命令处理，`Timestamp` 没有用于时效校验，也没有 nonce/command ID 持久去重。

Agent 以 root 运行，远程命令可读取容器日志、systemd 状态、ROS 图，并可触发更新。虽然使用参数数组而非 shell 拼接，仍存在越权、信息泄露、重放和扩大攻击面的风险。全局限频 map 也没有并发保护。

生产上应把诊断和 OTA 控制分离：

- MQTT 强制 mTLS、ACL 和每设备 topic；
- HMAC/签名必须配置，否则诊断 handler 不启动；
- 校验 timestamp、nonce、command ID、有效期和操作员授权；
- 危险命令使用细粒度 capability token 和双人审批；
- 输出脱敏、大小限制、审计和证据 ID；
- Agent 降权运行，特权操作通过窄接口 helper/service 执行。

## 5. P1：进入 L2 车队试点前的缺口

### P1-1：OCI 容器切换和权限需要收敛

- fallback 主容器默认为 privileged；
- 常用 host network、Docker socket、root 和大范围 bind mount；
- smoke test 仅运行约 3 秒，未复现真实 device、volume、network 和资源限制；
- stop/rename 失败时可能删除旧容器，损失唯一可回滚实例；
- batch rollback 的错误只写日志；
- backup 容器很快删除，没有跨重启确认窗口；
- 多容器 history/rollback 不完整。

应改为 digest pin、rootless/受限 OCI、read-only rootfs、逐容器 capability/device/seccomp/AppArmor 策略，并保留 previous deployment 直到 soak/commit 完成。

### P1-2：Manifest 还不是统一发布契约

当前 manifest：

- 使用非 strict YAML，字段拼写错误可能静默回落；
- hash 可选，manifest 本身无签名；
- 未知 module type 只告警并跳过，而不是拒绝整单；
- 只按列表顺序执行，没有依赖 DAG、冲突检测、兼容矩阵和原子组；
- `target_dir` 可指定绝对路径，授权范围过宽；
- archive、docker、systemd_service 的回滚语义不一致；
- 没有 release ID、车型范围、硬件范围、最低 bootloader、资源预算、激活条件、截止时间和 anti-rollback counter。

建议定义版本化 JSON/YAML schema，并对 canonical manifest 进行离线签名。解析必须 strict、限制字段和路径，执行前先生成完整 plan，再一次性判断可安装/可回滚。

### P1-3：前置条件和健康检查多处 fail-open

- 磁盘查询失败或解析失败时继续；
- 只检查 `/`，不覆盖 Docker data root、下载目录、A/B slot 和日志分区；
- 电量读取不到时默认通过；
- 没有车速、档位、驻车、充电、低压电源、温度、网络质量、剩余时间和维护窗口的统一 contract；
- process name 不是可靠的 ADAS 冗余证明；
- 默认健康检查可退化为“容器 running + 根分区可读”；
- 没有传感器质量、控制输出 sanity、Safety MCU/PHM handshake、首启 soak 和独立 watchdog 确认。

不同制品和车型应使用独立 health contract，检查失败或不可观测时默认拒绝安全关键更新。

### P1-4：自升级闭环仍不完整

- SHA-256 可缺失，没有独立签名；
- backup 失败仍继续替换；
- 跨文件系统时退化为 copy+truncate，不能保证断电原子性；
- 重启前发送 success；
- 没有新 Agent 版本的启动握手、观察窗口和向 hawkBit 补报 revert 结果；
- revert service 在每次启动时写入 `/etc/systemd/system`，职责和权限过重。

建议将 Agent 纳入系统镜像/RAUC，或使用独立的最小 supervisor 更新 Agent；不要让被更新进程自行声明最终成功。

### P1-5：证书和 Bootstrap 生命周期需要完善

- DDI 未消费 Bootstrap 证书；
- cert 目录权限在不同路径中不一致；
- cert/key 双文件 rename 不是一个原子事务，可能短暂不匹配；
- 没有 `fsync` 目录、密钥硬件保护、证书链 pin、吊销状态和异常续期退避策略；
- Proxy bootstrap 会把 bootstrap token、证书和私钥暂存于 hawkBit configData，扩大秘密暴露面；
- 清理 configData 是 best effort。

私钥应优先进入 TPM/HSM/TEE 或不可导出 keystore。若必须文件保存，需要 0700 目录、0600 key、原子 keypair 版本目录和切换指针。

### P1-6：归档和 systemd payload 的攻击面过大

ZIP 做了基础 zip-slip 检查，但没有明确拒绝 symlink、device node、setuid/setgid 和异常权限。Tar 直接调用系统 `tar -xzf`，缺少逐项路径与类型校验。Manifest 还可安装 systemd unit 和执行 payload 中的 start/stop script，这等价于 root 代码执行。

只有受信任签名者、明确 artifact type 和审批策略才能发布此类 payload；解包必须在受限 staging/sandbox 中完成，并限制目标根目录、文件类型、权限、大小、数量和解压比。

### P1-7：可观测性和证据不足

- Prometheus 默认监听 `:port`，没有认证/TLS/网卡绑定策略；
- `/health` 只表示 HTTP server 存活，不表示 OTA 系统健康；
- 没有 release/action/vehicle/component/evidence 的统一关联 ID；
- 没有持久安装日志、审批、前置条件快照、签名验证结果、slot 变化和回滚原因；
- 日志可能输出服务端响应 body、URL 和车辆信息；
- 没有脱敏、保留期、防篡改和车云时间同步要求。

### P1-8：仓库和发布制品治理不足

仓库根目录跟踪了约 15.5 MiB 的预编译 `agent` 二进制，但缺少与该文件直接绑定的源码 commit、构建器、编译参数、SBOM、签名和 provenance。`bin/` 下还存在本地多架构二进制。量产发布不能依赖“仓库里现成的二进制”。

应由受控 CI 从固定 commit 构建，生成版本信息、SBOM/VEX、测试报告、签名和不可变 digest；Git 仓库只保留源码、构建描述和必要的小型测试 fixture。

## 6. P2：L4 与量产体系化能力

1. **Uptane/TUF-equivalent 信任元数据**：root/targets/snapshot/timestamp、角色分离、过期、阈值签名、冻结和回滚防护。
2. **多 ECU 编排**：HPC、Safety MCU、传感器 ECU、网关、应用、模型、地图和标定的依赖 DAG 与原子组。
3. **安全行为**：升级模式、降级运行、故障隔离、MRM、Safety Supervisor 和独立确认者。
4. **模型 OTA**：模型签名、runtime/算力/精度兼容、shadow/canary、数据漂移和 previous model。
5. **库存与兼容性**：硬件件号、bootloader、BSP、rootfs、容器 digest、模型、地图、标定和 MCU 版本的统一 software inventory。
6. **SUMS/召回**：变更影响分析、批准、备案、车辆适用范围、安装记录、失败召回和长期证据。
7. **供应链**：SBOM、VEX、SLSA provenance、可复现构建、HSM 签名、密钥轮换/吊销和制品不可变存储。
8. **验证体系**：SIL/HIL/实车、断电、弱网、存储耗尽、证书过期、重复 action、取消、回滚失败和大规模灰度演练。

## 7. 与 AUTOSAR/AI 原生能力的功能映射

这里是能力对标，不要求照抄 AUTOSAR 实现。

| 目标能力 | AUTOSAR 对标 | aura-ota-agent 当前模块 | 主要缺口 |
|---|---|---|---|
| 更新请求与状态 | Adaptive UCM | DDI poller、feedback | 车端持久状态机、幂等、outbox |
| 执行生命周期 | Execution Management | systemd、Docker manager | 原子组、权限、启动确认、跨重启恢复 |
| 车辆模式 | State Management | VehicleStateCheck | 标准状态 contract、Safety Supervisor 许可 |
| 健康监控 | PHM | health checker、metrics | 独立监督、功能健康、soak、故障反应 |
| 诊断 | Diagnostic Management | MQTT diag、UDS skeleton | 安全诊断身份、DoIP/UDS 实现、审计和限权 |
| 身份与访问 | IAM/Crypto | Bootstrap、token、HMAC | DDI mTLS、硬件密钥、RBAC、吊销、重放保护 |
| 软件库存 | UCM inventory | configData、image history | 全组件 inventory、兼容关系、可信版本证明 |
| 数据持久化 | Persistency | JSONL history | 事务 journal、evidence store、掉电一致性 |
| 通信 | Communication Management | HTTP/DDI、MQTT | TLS、origin policy、ACL、网络分区与重试语义 |
| AI/模型更新 | AUTOSAR 无直接等价 | archive/manifest 可扩展 | 模型专用 manager、shadow/canary、安全 fallback |

## 8. 推荐模块拆分

不要继续把所有能力堆进一个 root Agent 进程。建议拆为：

| 模块 | 主要职责 | 权限边界 |
|---|---|---|
| `ota-ddi-adapter` | hawkBit DDI、mTLS、link policy、feedback outbox | 无安装权限 |
| `vehicle-update-manager` | action 状态机、策略、依赖、取消、恢复、证据 | 只调用受控 installer API |
| `release-verifier` | manifest schema、签名、Uptane/TUF metadata、anti-rollback | 只读 trust store |
| `system-installer` | RAUC/SWUpdate slot 安装和 boot confirmation | 仅块设备/bootloader 权限 |
| `oci-installer` | digest-pinned OCI 部署、资源和 sandbox policy | 仅容器运行时权限 |
| `content-installer` | 模型、地图、标定的 staging、激活和回滚 | 限定内容目录 |
| `ecu-update-gateway` | UDS/DoIP/AURIX、多 ECU session 和恢复 | 仅车辆诊断网络权限 |
| `vehicle-condition-provider` | 驻车、电源、温度、网络、冗余和 HMI consent | 只读车辆状态/受控许可 |
| `update-health-supervisor` | 首启、功能健康、soak、commit/rollback 决策 | 与被更新应用隔离 |
| `evidence-agent` | 安装证据、审计、脱敏、上传重试 | append-only 存储 |

在资源受限平台上可以合并进程，但接口、权限和状态所有权仍应保持上述逻辑边界。

## 9. 建议实施门禁

### Gate A：立即止血

1. 轮换并移除仓库中的 token；
2. 示例配置改为 HTTPS、无效占位 token、metrics 默认关闭；
3. 生产 profile 禁止 insecure TLS、空签名、公钥缺失和无 hash MCU；
4. 诊断在无 mTLS/HMAC 时完全禁用；
5. 将当前 SWUpdate、UDS 和 driver consent 标为 prototype-only。

### Gate B：可信最小 Demo

1. 使用几 KiB 的签名 manifest 和 archive artifact；
2. 建立 SQLite action journal 和 feedback outbox；
3. 实现 DDI per-device mTLS 与 same-origin link policy；
4. strict schema、未知字段/模块拒绝、签名 fail closed；
5. 用故障注入验证重复 action、断网、进程 kill 和补报。

### Gate C：L2 数采小规模试点

1. OCI digest + cosign 强制验证；
2. 受限容器权限和跨重启 rollback window；
3. 车辆前置条件、HMI consent、功能健康和 soak；
4. 安装证据、inventory、SBOM/VEX 和审计输出；
5. 远程 CI 完成单元、race、fuzz 和集成测试。

### Gate D：系统 A/B

1. 在 QEMU/测试板验证 RAUC 或完整 SWUpdate A/B contract；
2. 重启前只报告 `proceeding/rebooting`；
3. 新 slot 首启后由独立服务确认并 commit；
4. fallback 后恢复 action 并报告 rollback/failure；
5. 覆盖安装和首启各阶段断电测试。

### Gate E：L4 与多 ECU

1. 完成真实 UDS/DoIP/AURIX updater；
2. 建立 Unified Release Manifest 依赖 DAG 和原子组；
3. 接入 Safety MCU、PHM、MRM 和独立健康监督；
4. 完成 SIL/HIL/实车故障注入和大规模 rollout 演练；
5. 关闭 GB 44496、GB/T 47325、ISO 24089、网络安全和功能安全 release gates。

## 10. 当前适用性判断

| 使用场景 | 判断 |
|---|---|
| 本地 hawkBit + Agent 流程 Demo | **有条件可用**：先轮换 token，改 HTTPS，禁用不安全诊断 |
| L2 数采开发车 | **可整改试用**：只更新非安全关键 OCI/内容，保留人工恢复手段 |
| L2 小规模封闭车队 | **暂不满足**：需完成 Gate A-C |
| L2 量产车队 | **不满足**：缺系统 A/B、SUMS、供应链和长期证据 |
| L4 域控 | **不满足**：SWUpdate 未闭环、UDS 为 mock、无多 ECU 安全编排 |
| 具身智能模型/技能 OTA | **仅有通用入口**：缺模型专用验证、兼容、shadow/canary 和安全回退 |

## 11. 40 GiB WSL2 下的下一步

当前不应在本机编译 Yocto、hawkBit 或下载完整 Go 依赖。优先做低空间、高价值工作：

1. 先完成配置止血和 secret rotation；
2. 为 action journal、strict manifest、origin policy 编写纯 Go 单元测试；
3. 用 `httptest` + 临时目录模拟 DDI、断网、kill/restart 和 feedback outbox；
4. 只发布几 KiB 的签名测试制品，不拉取真实镜像/rootfs；
5. 将完整 `go test -race ./...`、容器集成测试和 A/B QEMU 测试放到远程 CI；
6. 实机工作按 Raspberry Pi/QEMU 验证状态机，再到 Jetson，最后接入 Safety MCU/HIL。
