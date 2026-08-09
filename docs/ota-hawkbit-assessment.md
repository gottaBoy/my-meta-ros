# hawkBit 汽车 OTA 适用性与当前 Fork 审计

## 1. 结论

截至 **2026-08-08**，结论分两层：

1. **Eclipse hawkBit 可以继续采用，但定位必须是云端车队 Campaign/设备管理服务。**
2. **`gottaBoy/hawkbit` 当前 `mydev` 分支不能直接作为量产 OTA 后端基线。**

hawkBit 擅长目标设备、软件模块、Distribution Set、分组灰度、审批、暂停、失败阈值、紧急停止和安装状态回传。它不负责车端 A/B 安装、Secure Boot、断电恢复、升级前置条件、跨 ECU 编排和最小风险行为，因此单独使用不能满足完整汽车 OTA 要求。

建议采用：

```text
Eclipse hawkBit Campaign
        + Vehicle Update Manager / AUTOSAR UCM Facade
        + RAUC A/B System Installer
        + OCI Application Manager
        + Signed Model/Map/Calibration Manager
        + Safety MCU Updater
        + Release Manifest / HSM / Audit Evidence
```

机器可读决策位于 `config/ota-stack.yaml`。

配套的车端执行器审计位于 `docs/aura-ota-agent-gap-analysis.md`。两份审计应一起使用：本文件回答 hawkBit 后端能做什么，车端文档回答 `aura-ota-agent` 是否能安全地完成安装、确认和恢复。

hawkBit、UCM Facade、RAUC、Bootloader 与独立健康确认的完整目标链路见 `docs/rauc-ucm-ota-architecture.md`。

## 2. 本次审计对象

| 项目 | 审计结果 |
|---|---|
| 仓库 | `gottaBoy/hawkbit` |
| 默认分支 | `master` |
| 实际定制分支 | `mydev` |
| `mydev` commit | `27967904650d37b18b564e6171f21a2f3846ee90` |
| Fork 基线 | Eclipse hawkBit 2026-03-20 附近的上游代码 |
| 自研提交 | 3 个，涉及 S3、WebSocket、Kubernetes 和部署逻辑 |
| 相对官方上游 | ahead 3、behind 209，已经分叉 |
| 官方基线 | Eclipse hawkBit 1.1.0 于 2026-07-03 发布 |
| 当前判断 | Demo 可整改使用，量产禁止直接发布 |

`master` 没有自研提交；`mydev` 才包含当前 ZOTA 定制。因此后续所有安全评审、SBOM、镜像和部署清单必须记录实际 branch 与 commit，不能只写仓库 URL。

## 3. hawkBit 能力边界

### 3.1 能做什么

| 能力 | 适用性 | 说明 |
|---|---|---|
| 设备/车辆 Target 管理 | 强 | 可维护 controller ID、属性、标签和状态 |
| 软件模块和 Distribution Set | 强 | 适合表达一个可分配的软件集合 |
| 批次与灰度发布 | 强 | 支持目标过滤、分组、级联执行和进度统计 |
| 审批、暂停和紧急停止 | 强 | 适合作为车队 Campaign 控制面 |
| DDI 设备接口 | 强 | 设备拉取分配、下载地址并回报状态 |
| DMF/Management API | 中到强 | 可与车队平台、工作流和运营系统集成 |
| 多租户和权限 | 中 | 具备基础能力，但生产配置和租户隔离必须单独验证 |
| 制品存储 | 中 | 可保存制品和 hash，但不等于汽车级签名与供应链安全 |

### 3.2 不能单独完成什么

| 汽车 OTA 能力 | hawkBit 单体 | 本项目承担者 |
|---|---|---|
| A/B rootfs 安装与 boot slot 切换 | 不负责 | RAUC + bootloader |
| Bundle 签名验证 | 不构成完整信任根 | RAUC keyring/HSM 签名体系 |
| Secure/Measured Boot | 不负责 | BSP、bootloader、TPM/HSM |
| 车辆状态和安全前置条件 | 不负责 | Vehicle Update Manager + Mode Manager |
| 电量、驻车、温度、网络、存储检查 | 不负责 | Vehicle Update Manager |
| 断电恢复和启动健康确认 | 不负责 | RAUC、bootloader、PHM |
| 跨 HPC/MCU/应用/模型依赖编排 | 能力不足 | Unified Release Manifest + component updaters |
| 防回滚、防冻结和元数据过期 | 不完整 | Uptane/TUF-equivalent metadata + policy |
| 失败后的安全状态和 MRM | 不负责 | Safety Supervisor + Safety MCU |
| SUMS、准入、召回和合规证据闭环 | 仅提供部分记录 | 合规平台、审批流程和证据仓库 |

## 4. `mydev` 分支阻塞问题

### 4.1 P0：必须先修复

#### P0-1：上游安全和缺陷修复断档

`mydev` 相对 Eclipse 上游落后 209 个提交。其基线早于官方 1.0/1.1 release，并错过了官方 1.0.4 明确标注的安全修复，以及 1.1.0 中 rollout、PostgreSQL、过滤和分布式锁等修复。

措施：

- 不在当前旧基线上继续堆补丁；
- 从官方受支持 release tag 创建新的组织 fork；
- 所有自研提交逐个 rebase/cherry-pick，并补充测试；
- 建立至少每周检查、关键安全修复 24/48 小时评估的 upstream sync SLA。

已确认的后续决策：**先同步 Eclipse hawkBit 官方最新受支持版本，再继续生产化开发。** 同步时不能只处理编译冲突，还要确认以下缺失修复是否完整进入新基线：

| 修复类别 | 当前旧基线错过的代表内容 | 对 OTA 的影响 |
|---|---|---|
| 安全修复 | 官方 1.0.4 未公开细节的安全修复、Netty 漏洞修复、安全扫描流水线修复 | 旧 fork 的实际漏洞暴露无法通过简单 diff 完整排除 |
| 认证与权限 | OAuth2 改进、AuthenticationDelegate、AccessContext、Bearer Token、审批身份修复 | 影响操作员身份、API 认证和发布审批可信性 |
| Rollout 状态机 | PostgreSQL 停止 rollout、零活动 Action force quit、成功/失败阈值、Cancel 最终状态 | 可能导致 Campaign 无法停止、错误继续发布或状态错误 |
| 车辆筛选 | RSQL 批量更新、否定过滤、自动分配审批和目标组修复 | 可能把更新分配给错误车辆或遗漏目标车辆 |
| 集群一致性 | JDBC Lock TTL、Distribution Lock、PostgreSQL 和分布式锁修复 | 影响多实例任务重复执行、并发冲突和 rollout 一致性 |
| 制品传输 | Range download 使用真实 seek | 影响大型 rootfs、模型和地图的断点续传效率与稳定性 |
| 审计可见性 | Action History 与 soft-delete 查询修复 | 影响问题追踪、召回和长期发布证据 |

由于官方安全修复可能有意不披露全部漏洞细节，不采用“只挑选看得懂的安全 commit”策略。正确做法是升级到官方受支持 release，并把自研差异缩减为可审计的小补丁集。

#### P0-2：生产配置包含默认管理员口令

`application.properties` 当前包含：

```properties
hawkbit.security.user.admin.password={noop}admin
```

这只能用于本机 Demo。生产环境必须删除静态管理员，接入 OIDC，使用强制 MFA、最小权限和 rollout 双人审批。

#### P0-3：设备认证策略过宽

当前同时启用 target token 和 gateway token。Gateway token 可以代表租户内多个设备，泄露后的影响面过大。

生产建议：

- DDI 使用每车/每设备 mTLS 身份；
- Gateway token 默认关闭；
- Token 只作为受限迁移手段，并具备轮换、吊销和异常检测；
- DDI 与 Management API 使用不同域名、证书、WAF 和网络策略。

#### P0-4：Management、DDI 与通用入口未隔离

生产 Ingress 的三个域名都把 `/` 转发到同一个服务，没有展示 mTLS、路径白名单或 Management API 内网限制。结果是不同入口可能暴露同一组端点。

必须按接口面拆分：

```text
ddi.example        -> 仅 DDI 路径，设备 mTLS，限流
mgmt.internal      -> 仅 Management/UI，OIDC，办公网/VPN
artifact.example   -> 只读签名 URL/CDN，不暴露管理接口
```

#### P0-5：WebSocket 缺少明确的租户和订阅授权

新增 STOMP endpoint 使用 `setAllowedOriginPatterns("*")`，所有事件发布到全局 `/topic/events/*`，消息中没有 tenant 分区，也没有看到入站订阅授权或用户级 destination。

风险包括跨租户事件泄露、跨站 WebSocket 使用和未授权订阅。应删除通配 Origin，增加握手认证、消息级授权、租户 topic、速率限制和安全测试；在完成前建议关闭该功能。

#### P0-6：事务后事件被改为无界异步线程池

`AfterTransactionCommitExecutor` 被改成 `Executors.newCachedThreadPool()`：

- 线程数无上限，可能因事件洪峰耗尽资源；
- 事件可能乱序；
- 进程退出时 daemon 线程可能丢事件；
- 没有 backpressure、持久化、重试和 dead-letter；
- 可能丢失 tenant、安全上下文和日志上下文。

OTA 状态事件不能依赖这种 best-effort 内存线程池。应恢复上游语义，或使用 transactional outbox + RabbitMQ/Kafka，并验证幂等、顺序和恢复。

#### P0-7：HPA 与单实例配置互相矛盾

应用配置明确关闭远程事件并假设单实例，Kubernetes 却配置 HPA 到 3 个副本。多副本下缓存、事件、WebSocket 和任务执行可能不一致。

在完成集群一致性设计前：

- 固定单副本并接受不可用窗口；或
- 启用并验证 RabbitMQ/远程事件、分布式锁、共享制品存储和缓存一致性后再扩容；
- 增加 PDB、反亲和、滚动升级和数据库迁移策略。

#### P0-8：S3 未配置时会退回容器本地文件系统

自研 S3 配置只在 endpoint 存在时生效，缺失时回退 `FileArtifactStorage`。当前 Deployment 没有持久卷，也没有在仓库内展示 S3 Secret 注入，因此误配置会使制品写入容器临时磁盘并在重建后丢失。

生产 profile 应 fail closed：S3 配置不完整就拒绝启动，不允许静默回退。

#### P0-9：部署脚本跳过测试并使用 SNAPSHOT/可变 tag

部署脚本使用 `mvn ... -DskipTests`、`*-SNAPSHOT.jar`，并允许 `latest` tag。OTA 控制面必须使用经过测试、签名、SBOM/CVE 门禁并以 digest 锁定的不可变镜像。

### 4.2 P1：进入车队试点前修复

#### S3 自研实现

- object key 使用 SHA-1；SHA-1 只能作为兼容索引，不能作为信任判断；
- `deleteByTenant` 只处理第一批对象，没有 pagination；
- 单对象删除失败只写 warning，可能违反删除和留存策略；
- `existsBySha1` 把权限、网络、限流等错误都当成“不存在”；
- 使用静态 Access Key，没有工作负载身份或短期凭证；
- 没有展示 bucket versioning、object lock、SSE-KMS、生命周期和备份；
- 没有新增单元测试、故障测试和 MinIO/TOS 集成测试。

#### 运行和基础设施

- SQL 参数和业务 DEBUG 日志默认开启，可能泄露设备、凭证或运营数据；
- Swagger UI 在生产配置中开启；
- 缺少 NetworkPolicy、PodDisruptionBudget、seccomp、只读根文件系统和专用 ServiceAccount；
- 健康检查只使用通用 `/actuator/health`，没有证明数据库、对象存储和事件通道均可用；
- 没有数据库备份恢复、对象存储恢复和灾备演练证据；
- 2 GiB 通过应用服务器上传会放大 JVM、Ingress 和带宽压力，应评估对象存储直传和 CDN。

## 5. 与标准和能力模型的关系

| 要求/能力 | hawkBit 覆盖 | 仍需补齐 |
|---|---|---|
| GB 44496-2024 软件升级 | 部分：目标分配、Campaign、状态和记录 | SUMS、车辆前置条件、用户影响、兼容性、安全安装、恢复、生产一致性 |
| GB/T 47325-2026 车联网在线升级安全测试 | 部分：认证接口和发布控制 | 签名信任链、防回滚、防冻结、攻击测试、断电/网络/空间异常和恢复 |
| GB/T 45493-2025 OTA 召回 | 较有价值：目标筛选、暂停、失败统计 | 召回决策、用户/监管流程、长期证据和车型生产配置关联 |
| GB 44495-2024 整车信息安全 | 部分：身份和权限框架 | TARA、漏洞管理、密钥、监测、响应和供应链完整性 |
| ISO 24089 / UNECE R156 | 部分：车队更新执行记录 | SUMS、RXSWIN/版本治理、组织过程、审计和型式批准材料 |
| AUTOSAR Adaptive UCM | 后端 Campaign 来源 | Vehicle Update Manager 提供 UCM Facade、状态和依赖适配 |
| Uptane/TUF | 不等价 | 离线根、角色分离、threshold signing、expiry、snapshot 和防冻结机制 |

因此，满足标准的对象应是**完整 OTA 管理体系和证据链**，不是某个开源服务器组件。

## 6. 推荐目标架构

```mermaid
flowchart LR
    subgraph Engineering[工程与发布域]
        CI[Build / Test / SBOM / CVE]
        Manifest[Unified Release Manifest]
        HSM[Offline Root + HSM Signing]
        Registry[Immutable Artifact Registry]
        CI --> Manifest --> HSM --> Registry
    end

    subgraph Cloud[车队 OTA 控制面]
        HawkBit[Eclipse hawkBit<br/>Target / Campaign / Rollout]
        Audit[Immutable Audit / Evidence]
        IAM[OIDC / MFA / Approval]
        Registry --> HawkBit
        IAM --> HawkBit
        HawkBit --> Audit
    end

    subgraph Vehicle[车端域控]
        Agent[DDI Client<br/>per-device mTLS]
        UCM[Vehicle Update Manager<br/>UCM Facade]
        Policy[Mode / Power / Network / Storage Policy]
        RAUC[RAUC A/B System Installer]
        Apps[OCI Application Manager]
        Models[Model / Map / Calibration Manager]
        Health[Boot Health / PHM / Rollback]
        Agent --> UCM
        Policy --> UCM
        UCM --> RAUC --> Health
        UCM --> Apps --> Health
        UCM --> Models --> Health
    end

    subgraph SafetyIsland[安全 MCU]
        MCUUpdater[Safety MCU Updater]
        SafeState[Independent Safe State]
        MCUUpdater --> SafeState
    end

    HawkBit -->|assignment + metadata| Agent
    Health -->|inventory + result| Agent
    Agent -->|status + evidence ID| HawkBit
    UCM --> MCUUpdater
```

## 7. 分制品更新策略

| 制品 | hawkBit 表达 | 车端执行器 | 激活/回滚 |
|---|---|---|---|
| Boot/kernel/rootfs/基础 ROS 2 | System Distribution Set | RAUC | A/B slot、boot health、slot rollback |
| OCI 应用 | Application Distribution Set | Kanto/OCI Manager | digest 切换、健康检查、previous digest |
| AI 模型 | Model Distribution Set | Model Runtime Manager | 签名模型、兼容性、shadow/canary、previous model |
| 地图/标定 | Content Distribution Set | Content Manager | 原子目录/索引切换、previous content |
| Safety MCU 固件 | ECU Distribution Set | Diagnostic/MCU Updater | ECU recovery partition 或 bootloader rollback |

所有 Distribution Set 必须引用同一个 `release_id` 和 Unified Release Manifest。hawkBit 负责“给谁、何时、进行到哪”，Vehicle Update Manager 负责“现在是否安全、按什么顺序、失败后怎么办”。

## 8. 建议改造顺序

### Gate 0：立即阻断量产发布

1. 当前 `mydev` 标记为 prototype-only；
2. 禁止使用默认 `admin/admin`；
3. 禁止 `latest`、SNAPSHOT 和 skip-tests 发布；
4. 导出现有车辆、Distribution Set、Action 和审计数据备份；
5. 明确线上实际 image digest、branch 和 commit。

### Gate 1：迁移到受支持上游

1. 以 Eclipse hawkBit 官方受支持 release 创建新分支；
2. 逐个移植 S3、manifest、WebSocket 和部署改动；
3. S3 和异步事件改动必须先补测试；
4. 生成差异 SBOM、CVE 和许可证报告；
5. 使用不可变容器 digest 部署到预生产环境。

同步完成必须保存以下证据：

```text
upstream_tag
upstream_commit
fork_commit
sync_date
carried_patch_list
dropped_patch_list
upstream_test_report
custom_regression_report
database_migration_report
sbom_and_cve_report
container_image_digest
```

若 fork 仍落后于官方受支持安全 release，`G-CYBER`、`G-SUPPLY-CHAIN` 和 `G-RELEASE` 必须保持失败状态。

### Gate 2：后端安全加固

1. OIDC + MFA + RBAC + rollout approval；
2. DDI 每设备 mTLS，关闭共享 Gateway token；
3. 拆分 DDI/MGMT/Artifact ingress；
4. S3 fail-closed、SSE-KMS、versioning、备份恢复；
5. PostgreSQL HA、迁移、备份和故障恢复；
6. audit log 输出到不可变证据存储。

### Gate 3：车端闭环

1. 以 `aura-ota-agent` 为原型实现 DDI Adapter 与 Vehicle Update Manager，但先关闭其审计中的 P0；
2. 接入 RAUC signed bundle 和 bootloader rollback；
3. 实现驻车、电量、网络、温度、存储和模式前置条件；
4. 实现断电、下载中断、空间不足、安装失败、首启失败测试；
5. 更新后回报 component version、slot、result、evidence ID。

### Gate 4：L4 与多 ECU

1. Unified Release Manifest 描述 HPC、MCU、应用、模型、地图和标定依赖；
2. Safety MCU 独立确认可更新模式和 safe state；
3. 失败时执行确定性恢复或 MRM；
4. 完成 SIL/HIL/实车升级与故障注入；
5. 关闭 GB 44496、GB/T 47325、功能安全和网络安全 release gates。

## 9. 是否满足不同阶段要求

| 使用场景 | 结论 |
|---|---|
| 本地 UI/DDI Demo | **有条件满足**：删除默认口令，固定镜像版本即可验证流程 |
| L2 数采设备小规模试点 | **部分满足**：需要官方新基线、mTLS、RAUC、S3/DB 可靠性和审计 |
| L2 量产车队 | **暂不满足**：需补齐 HA、安全供应链、SUMS、召回和长期证据 |
| L4 域控量产 OTA | **不满足**：缺 Vehicle Update Manager、多 ECU 安全编排和 HIL/实车证据 |
| 具身智能应用/模型更新 | **仅可做 Campaign**：模型签名、兼容性、资源和安全 fallback 由独立管理器实现 |

## 10. 下一步最小验证

不在当前 40 GiB WSL2 环境编译整个 hawkBit。优先在现有服务器或远程 CI 完成：

1. 输出线上镜像 digest、Git commit、数据库版本和关键配置脱敏快照；
2. 创建一个 mock vehicle target；
3. 发布一个只有几 KiB 的签名测试 manifest，不发布真实 rootfs；
4. 验证分组、审批、暂停、失败阈值、取消和状态回传；
5. 验证未授权设备、错误证书、过期元数据、重复 Action 和重放请求；
6. 将结果写入 `G-OTA`、`G-CYBER` 和 `G-RELEASE` 证据目录。

## 11. 参考

- 当前 fork：<https://github.com/gottaBoy/hawkbit>
- Eclipse hawkBit：<https://github.com/eclipse-hawkbit/hawkbit>
- Eclipse hawkBit Security：<https://github.com/eclipse-hawkbit/hawkbit/security>
- RAUC：<https://rauc.io/>
- Uptane：<https://uptane.org/>
- AUTOSAR Adaptive Platform：<https://www.autosar.org/standards/adaptive-platform>
- GB 国家标准信息：<https://openstd.samr.gov.cn/>
