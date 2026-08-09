# ZEOL 与 zota-cli/aura-ota-agent 电检职责边界

## 1. 结论

截至 **2026-08-09**，`/home/my/autodrive/zeol` 已经是独立的 L2/L4 域控 EOL 电检平台，具备 Pipeline、SSH 车辆连接、Web UI、CLI、检查器注册、报告存储/同步、操作员流程、ZOTA Provisioning 和 ZOTA Readiness 检查。

因此职责应收敛为：

> **ZEOL 负责工位电检编排和放行报告；zota-cli 只保留稳定的只读 OTA/UCM 状态客户端；aura-ota-agent 只保留更新安全所需的 Preflight、Runtime Health、Boot Confirm 和受限远程诊断。**

`zota-cli eol` 和 Agent 的 `diag.eol` 不应继续作为第二套电检系统保留在量产车端。

### 1.1 第一版职责收敛状态

截至 **2026-08-09**，三个实际仓库的工作树已完成第一版低风险收敛：

- `zota-cli eol` 不再运行内置 EOL，实现保留旧参数兼容并返回 ZEOL 迁移提示；
- `zota-cli status --json` 保持不变，继续兼容 ZEOL `zota_readiness`；
- Agent 远程诊断白名单移除 `diag.eol`；
- Agent 移除调用 `zota-cli update` 的 `diag.trigger_update`；
- Agent 配置 MQTT Diagnostics Broker 时必须同时提供 HMAC Secret，否则命令通道不启动；
- ZEOL `zota_provision` 新增 `verify_only` 量产语义别名，内部按 `reuse_only` 执行，不进行 SSH 安装或修复。

验证结果：

- `aura-ota-agent`: `go test ./...` 通过；
- `zota-cli`: `go test ./...` 通过；
- `zeol`: `go test ./...` 通过；
- `zota-cli eol --vin VIN001 --groups sensors --json` 返回 ZEOL 迁移提示和退出码 `2`；
- 测试只使用本机 `httptest`/Mock，不访问车辆、Docker 或 MCU。

第一版暂未处理：

- 删除 `zota-cli/internal/eol` 历史源码和示例配置；
- 将 `status --json` 改为 UCM IPC；
- 诊断 Timestamp 签名、freshness、持久 nonce 和 RBAC；
- 将 Yocto 产品 Pipeline 默认值切换为 `verify_only`；
- ZEOL Production SSH、Pipeline 签名和双人安全审批闭环。

## 2. 实际仓库基线

| 项目 | 当前情况 |
|---|---|
| ZEOL 仓库 | `/home/my/autodrive/zeol` |
| Commit | `7c6e4fd2c5d5` |
| 工作区 | 干净 |
| 规模 | 约 262 MiB |
| Pipeline | `K_ZSD_A_L2.yaml`、`K_ZSD_B_L4.yaml` |
| 主要连接 | SSH 到目标域控，WebSocket 到浏览器 |
| 报告 | 本地存储、HTML、Summary、同步 |

本次只做静态审计，没有启动 ZEOL Server、连接车辆、调用 Docker 或执行 EOL Pipeline。

## 3. ZEOL 已覆盖的能力

### 3.1 电检编排与报告

ZEOL 已提供：

- L2 和 L4 独立 Pipeline；
- Stage 依赖、并行/串行、`required`、`continue/pause`；
- Web UI、CLI、WebSocket 实时进度；
- JSON/HTML 报告、历史记录和同步；
- 操作员、主管、安全批准和后续云端 RBAC 预留；
- 硬件、网络、云端、软件、传感器、标定、底盘、算法和安全冗余分类。

### 3.2 检测执行器

当前 Checker 包括：

- GPU、文件、进程、systemd、Docker 和容器内检查；
- Ping、DNS、HTTP、iperf3、SSH 和服务连通性；
- Camera/LiDAR/IMU/GNSS、ROS Topic 和图像采集；
- CAN、UDS、底盘、供电和故障注入；
- 车辆版本、标定和 Registry；
- `zota_provision` 和 `zota_readiness`。

因此 `zota-cli eol` 中简化的 process/ping/http/dns/docker/ROS/UDS 检查已经重复，而且成熟度明显低于 ZEOL。

### 3.3 ZOTA 专项能力

`zota_readiness` 明确设计为只读检查，当前通过 SSH 调用：

```text
zota-cli status --json --config <path>
```

并检查：

- zota-cli/Agent 版本和能力；
- Agent systemd unit；
- VIN、vehicle_type 和配置一致性；
- ZOTA URL、Bootstrap 状态；
- Docker Container、当前镜像和运行状态；
- Manifest/State Root。

`zota_provision` 当前还能通过 SSH 安装/更新 `zota-agent`、`zota-cli`、配置、车辆信息和 systemd service，然后再使用 `status --json` 验证。

## 4. zota-cli 应保留什么

### 4.1 量产车端保留

| 能力 | 是否保留 | 说明 |
|---|---|---|
| `status --json` | 必须保留 | ZEOL `zota_readiness` 已依赖，应作为版本化稳定契约 |
| `version` | 保留 | 工位和售后检查 CLI/UCM 协议兼容性 |
| `doctor` | 保留但重新定义 | 只检查 OTA/UCM 自身、RAUC、磁盘、身份、Runtime Adapter，不作为整车 EOL |
| `inventory --json` | 建议新增 | 输出 Rootfs Slot、Bundle、OCI digest、模型、标定和 ECU 版本 |
| `health --json` | 建议新增 | 输出 UCM/Boot/Runtime Health，不直接执行工位测试 |
| `events --json` | 建议新增 | 提供最近更新、回滚和失败证据供 ZEOL 读取 |

Stage 1 后，`zota-cli status/doctor/inventory/health` 应通过本地认证 UCM IPC 获取数据，不再直接读取多个状态文件、Docker Socket 或执行器内部目录。

### 4.2 从量产车端移除

| 能力 | 处理 |
|---|---|
| `eol` | 废弃并从 Production Build 移除，由 ZEOL Pipeline 统一实现 |
| `provision` / `cert` | 从 Vehicle CLI 拆出；由 ZEOL/Factory Provisioning Service 编排 |
| EOL 配置和 Report | 不再安装到 `/etc/zota-cli`，避免双份放行标准 |
| 直接 Docker/ROS/UDS 电检 | 由 ZEOL Checker 执行，车端只提供受控接口或工具 |

为避免现有工位立即中断，可以保留一个发布周期的隐藏兼容入口，但它只能打印迁移提示并返回明确的 deprecated 状态，不能继续生成正式放行报告。

## 5. aura-ota-agent 应保留什么

### 5.1 必须保留的运行期能力

这些能力不是 EOL，不能因为已有 ZEOL 就删除：

- OTA 前置条件：驻车、车速、档位、电量、温度、磁盘和更新模式；
- Boot Confirm：RAUC Slot、Persistent Data、Native Services、Docker runtime 和 Bootstrap；
- 更新后健康检查和 Soak；
- Docker/OCI candidate、active、previous 状态；
- 更新事务 Journal、Outbox、Inventory 和 Evidence；
- L4 Safety Gateway、Safety MCU、MRM 和再激活许可；
- 运行期异常和远程售后诊断所需的结构化只读快照。

ZEOL 是工位工具，车辆离开工厂后可能不存在；Agent 的运行期健康和 OTA 安全链必须始终随车存在。

### 5.2 应删除或重构的诊断命令

| 当前命令 | 建议 |
|---|---|
| `diag.eol` | 删除，由 ZEOL 负责 |
| `diag.trigger_update` | 删除；它调用 `zota-cli update`，形成第二更新事务入口 |
| `diag.doctor` / `diag.status` | 改为返回 UCM 结构化快照，不 shell out 到 Docker/CLI |
| `diag.systemctl` | 改为固定 Unit allowlist，不接受任意 service 参数 |
| `diag.container_logs` | 改为固定 Container allowlist、脱敏、大小限制和审计 |
| `diag.ros2_node_list/topic_hz` | 可作为售后诊断保留，但不作为正式 EOL 报告来源 |
| `diag.shadow_verify` | 归入 Stage 2 OCI Health Contract，不作为通用远程命令 |

当前 MQTT Diagnostics 还存在以下量产阻断问题：

- HMAC Secret 为空时仍接受白名单命令；
- HMAC 只覆盖 `id:cmd:params`，没有覆盖 Timestamp；
- Timestamp 没有 freshness 校验；
- 没有持久 nonce/command ID 去重，重启后可重放；
- 共享 HMAC 不是每车非对称身份和细粒度授权；
- `diag.trigger_update` 绕过唯一 UCM 事务所有者原则。

因此生产默认应关闭该命令通道，待 mTLS、签名命令、freshness、RBAC 和 Evidence 完成后再按最小命令集启用。

## 6. 已发现的直接缺陷

### 6.1 Agent `diag.eol` 当前实际不可用

Agent 当前执行：

```text
zota-cli eol [--groups <groups>] --json
```

但 `zota-cli eol`：

- 必须传入 `--vin`；
- 没有注册 `--groups`；
- Agent 没有传 VIN。

因此无论是否传 params，该调用都无法形成正确的 EOL 执行。继续保留只会造成“看起来有远程 EOL、实际不可用”的假能力。

### 6.2 zota-cli EOL 成熟度不足

- ROS Topic 和 UDS 路径主要依赖 Mock；
- process fallback 使用 `sh -c` 拼接配置参数，存在命令注入面；
- 没有 ZEOL 的 Pipeline 版本、操作员、安全批准和报告同步；
- 没有 L2/L4 产品级完整检查矩阵；
- 无法成为唯一的出厂放行证据来源。

## 7. 目标调用关系

```mermaid
flowchart LR
    Operator[产线操作员] --> ZEOL[ZEOL Station]
    ZEOL --> Pipeline[Signed and Versioned L2/L4 Pipeline]
    Pipeline --> Checkers[Hardware / Network / ROS / CAN / UDS / Docker Checkers]
    Pipeline --> SSH[Restricted SSH or Vehicle Diagnostic API]
    SSH --> Vehicle[Vehicle Domain Controller]
    Vehicle --> CLI[zota-cli Read-only Client]
    CLI --> IPC[Authenticated UCM IPC]
    IPC --> UCM[aura-ota-agent UCM]
    UCM --> Snapshot[Inventory / Health / Evidence Snapshot]
    ZEOL --> Report[EOL Report and Release Evidence]
```

关键原则：

- ZEOL 不直接触发 OTA 更新；
- ZEOL 可以验证版本、健康和 Evidence；
- 需要安装或修复时，创建受控 Provisioning/Update Action，而不是调用 `zota-cli update/apply`；
- UCM 不负责生成 EOL 放行报告；
- EOL 报告不能替代 OTA Runtime Health，也不能替代法规准入证据。

## 8. Yocto/Stage 0 后 Provisioning 的变化

当前 ZEOL `zota_provision` 会通过 SSH 把 Agent/CLI 二进制写入 `/usr/local/bin` 并安装 systemd service。这适用于当前开发车或 Ubuntu 基线，但不适合未来 Yocto/RAUC 量产镜像。

Stage 0 后应提供两种模式：

### Legacy/Development 模式

- 允许 ZEOL 安装或修复 Agent/CLI；
- 只用于开发车、实验室或存量 Ubuntu 车辆；
- 明确标记为非 Yocto Production Profile。

### Yocto Production 模式

- Agent、CLI、systemd unit 和公钥随 Rootfs/RAUC Bundle 安装；
- ZEOL 只能验证版本、配置、设备身份、服务状态和 UCM Capability；
- 禁止通过 SSH 覆盖 `/usr/bin`、`/usr/local/bin` 或 systemd unit；
- 软件修复必须走 RAUC/UCM；
- ZEOL 负责首次身份 Enrollment、MES 绑定和验证，但私钥应在设备受保护环境生成或导入。

## 9. ZEOL 自身仍需补强

把 EOL 统一到 ZEOL 不代表 ZEOL 已经达到量产安全基线。当前仍需：

- Production 强制 `known_hosts`，禁止 `InsecureIgnoreHostKey` fallback；
- 优先短期 SSH Certificate/设备证书，减少固定用户名密码；
- 密码不得通过 CLI、Web API、日志或 `sudo -S` 长期传递；
- 后端强制 RBAC 和 L4 双人安全批准，不能只靠前端角色显示；
- Pipeline 签名、版本冻结、发布审批和回退；
- SSH 命令最小权限 Helper/allowlist，减少工位获得整机 Root Shell；
- Provisioning Token、设备身份和报告 Evidence 的安全存储；
- EOL 结果与 VIN、硬件序列号、软件 Release、Pipeline digest 和操作员身份绑定。

## 10. 推荐迁移顺序

1. 冻结 ZEOL 为唯一 EOL Pipeline 和正式报告来源；
2. 固定 `zota-cli status --json` Schema，增加兼容测试；
3. 已将 `zota-cli eol` 改为 ZEOL 迁移入口，下一步从量产构建清单移除历史 EOL 包；
4. 已从 Agent 白名单删除 `diag.eol` 和 `diag.trigger_update`；
5. 将 Agent 诊断改为 UCM 结构化 Health/Inventory/Evidence；
6. ZEOL `zota_readiness` 逐步改用 UCM IPC/API，而不是读取 Agent 内部状态；
7. Stage 0 Yocto 镜像完成后，将 `zota_provision` 的量产模式改成 verify/enroll-only；
8. 完成 ZEOL SSH、RBAC、Pipeline 签名和 Evidence 加固后再作为正式工位放行工具。

## 11. 代码依据

- `zeol/README.md`：L2/L4 Pipeline、检查分类和报告定位；
- `zeol/pipelines/K_ZSD_A_L2.yaml`、`zeol/pipelines/K_ZSD_B_L4.yaml`：实际工位流程；
- `zeol/internal/checker/zota_readiness.go`：只读调用 `zota-cli status --json`；
- `zeol/internal/checker/zota_provision.go`：动态安装和验证 Agent/CLI；
- `zeol/internal/checker/uds.go`：UDS/CAN 检查；
- `zeol/internal/checker/ssh_pool.go`：SSH Host Key 和认证策略；
- `zeol/docs/PERMISSIONS.md`：当前 RBAC 仍是预留状态；
- `zota-cli/internal/cli/eol.go`、`zota-cli/internal/eol/eol.go`：简化 EOL 实现；
- `aura-ota-agent/internal/diag/handler.go`：`diag.eol` 和 `diag.trigger_update`；
- `aura-ota-agent/internal/diag/signature.go`：HMAC 未覆盖 Timestamp；
- `aura-ota-agent/internal/diag/types.go`：当前远程诊断命令白名单。
