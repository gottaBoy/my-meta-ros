# 中国量产合规与行业标准工具链方案

基线日期：2026-08-08

## 1. 结论与边界

本项目需要从“能构建、能运行”升级为“可证明、可追溯、可审计”。

工具链的目标是持续生成以下证据：

```text
标准/法规适用性
  -> 系统和安全需求
  -> 架构与接口设计
  -> 源码、配置、模型和数据
  -> 构建与供应链制品
  -> 单元/集成/SIL/HIL/实车测试
  -> 风险、豁免和审批
  -> 发布证据包与监管申报材料
```

必须明确：

- 工具、脚本和测试报告只能支持合规工程，不能自动宣称满足国标。
- 强制国标条款必须基于合法获取的正式全文，由法规、功能安全、网络安全、数据合规、认证和测试机构共同确认。
- 本仓库保存轻量索引、配置和哈希；大型扫描库、仿真结果、录像和正式报告存放在受控对象存储或制品库。
- 整车级合规还涉及组织管理体系、供应商、生产一致性、售后、漏洞响应、召回和监管备案，不能只检查域控软件。

## 2. 中国标准基线

### 2.1 已生效强制国标

截至 2026-08-08，以下三项强制国标已于 **2026-01-01** 生效：

| 标准 | 平台影响 | 工具链核心证据 |
|---|---|---|
| GB 44495-2024《汽车整车信息安全技术要求》 | 网络安全管理、整车安全技术、漏洞和事件响应 | TARA、安全概念、访问控制、密码、日志、渗透/模糊测试、漏洞闭环 |
| GB 44496-2024《汽车软件升级通用技术要求》 | 软件升级管理体系、车辆升级技术、版本和异常处理 | 发布清单、签名、依赖、前置条件、升级/回滚/断电测试、安装记录 |
| GB 44497-2024《智能网联汽车 自动驾驶数据记录系统》 | 自动驾驶数据记录、时间、完整性、读取和隐私 | 数据字典、触发规则、时间完整性、留存、读取工具和验证报告 |

这三项标准直接决定当前工具链的最低发布门禁，不能延后到“量产前再补”。

### 2.2 即将实施的标准

| 标准 | 实施日期 | 当前动作 |
|---|---:|---|
| GB/T 47325-2026《车联网在线升级安全技术要求与测试方法》 | 2026-10-01 | 立即建立 OTA 攻击、异常、签名、完整性、回滚和恢复测试 |
| GB 47955-2026《汽车整车组合驾驶辅助系统安全要求》 | 2027-01-01 | L2/组合辅助驾驶产品提前建立驾驶员交互、系统边界、降级和安全测试 |

另有“智能网联汽车 自动驾驶系统安全要求”强制国家标准项目正在研制，当前只能作为 watchlist，不能把计划号当成已发布标准。

### 2.3 重要推荐国标

| 标准 | 作用 |
|---|---|
| GB/T 34590-2022 系列 | 道路车辆功能安全，建立 HARA、安全目标、FSC/TSC、安全分析和安全案例 |
| GB/T 43267-2023 | 预期功能安全，处理功能不足、触发条件和未知不安全场景 |
| GB/T 44721-2024 | 自动驾驶系统通用技术要求，覆盖 ODD、动态驾驶任务、回退和系统测试 |
| GB/T 40429-2021 | 驾驶自动化分级和人车责任边界 |
| GB/T 40861-2021 | 汽车信息安全通用技术要求 |
| GB/T 41871-2022 | 汽车数据处理安全，覆盖分类、最小化、存储、传输、删除和审计 |
| GB/T 39786-2021 | 密码应用基本要求，按适用性建立密码和密钥生命周期 |
| GB/T 45493-2025 | 基于 OTA 的汽车产品召回实施要求 |

### 2.4 法规与监管要求

工具链还需覆盖：

- 《汽车数据安全管理若干规定（试行）》，自 2021-10-01 施行。
- 2025 年《关于进一步加强智能网联汽车产品准入、召回及软件在线升级管理的通知》带来的准入、召回、OTA 和生产一致性要求。
- 《汽车数据出境安全指引（2026版）》带来的数据出境识别、分类和路径选择。
- 数据安全法、个人信息保护法、网络安全法及网络数据安全管理要求。
- 工信、市场监管和网信部门的车型准入、OTA 备案、召回和数据监管要求。

## 3. 国际最新对标

| 标准/体系 | 对标用途 |
|---|---|
| ISO 26262:2018 | 功能安全生命周期和安全案例 |
| ISO 21448:2022 | SOTIF |
| ISO/SAE 21434:2021 | 网络安全工程和 CSMS |
| ISO 24089:2023 | 软件升级工程和 SUMS |
| ISO/PAS 8800:2024 | 车辆 AI 安全、数据和模型生命周期 |
| ISO/TS 5083:2025 | L3/L4 ADS 设计、验证、确认和部署后安全活动 |
| UNECE R155/R156 | 网络安全和软件升级国际准入参考 |
| AUTOSAR R25-11 | Classic/Adaptive 平台能力和接口参考 |
| Automotive SPICE 4.0 | 当前过程评估基线 |
| Automotive SPICE 4.1 | 新兴版本，持续关注客户和评估机构采用情况 |
| Eclipse S-CORE | 开源安全车载核心和可验证平台服务参考 |

ISO/TS 5083:2025 替代了已撤销的 ISO/TR 4804:2020，应成为 L4 ADS 安全总框架的重要参考。其第二版已启动修订，因此既要使用当前正式版，也要维护标准 watchlist。

## 4. 合规工具链总体架构

```mermaid
flowchart TB
    subgraph Standards[标准、法规与客户要求]
        CN[中国强制/推荐国标]
        INT[ISO / UNECE / AUTOSAR / ASPICE]
        Customer[OEM / 客户 / 项目要求]
    end

    subgraph Governance[治理与分析]
        Applicability[适用性分析]
        Req[需求与追溯]
        HARA[HARA / Safety Case]
        SOTIF[SOTIF / Scenario Catalog]
        TARA[TARA / Cybersecurity Case]
        Data[数据合规评估]
        AI[AI Safety Case]
    end

    subgraph Development[开发与构建]
        Git[Git / Review / Configuration]
        Static[SAST / Coding Rules / Secrets]
        Yocto[Yocto / KAS / Vendor BSP]
        Model[Model / Dataset Pipeline]
        SBOM[SBOM / License / CVE / Provenance]
    end

    subgraph Verification[验证与确认]
        Unit[Unit / Component / Fuzz]
        QEMU[QEMU / ptest / testimage]
        SIL[SIL / Scenario / Replay]
        HIL[HIL / Fault Injection]
        Vehicle[Vehicle / Regulatory Tests]
        OTA[OTA / Power Loss / Rollback]
        Recorder[Recorder / Readout / Integrity]
    end

    subgraph Release[发布和运行]
        Evidence[Signed Evidence Index]
        Gate[Independent Release Gates]
        Filing[Admission / OTA / Recall Filing]
        Monitor[Vulnerability / Incident / Field Monitoring]
    end

    Standards --> Applicability --> Req
    Req --> HARA
    Req --> SOTIF
    Req --> TARA
    Req --> Data
    Req --> AI
    Governance --> Development
    Git --> Yocto --> SBOM
    Git --> Static
    Model --> SBOM
    Development --> Verification
    Verification --> Evidence --> Gate --> Filing
    Filing --> Monitor --> Applicability
```

## 5. 工具链能力分层

### 5.1 标准与需求治理

需要建立：

- 标准/法规版本、状态、实施日期和适用产品矩阵。
- 每个项目的适用性分析，不适用项必须有理由和批准。
- 稳定需求 ID，关联标准条款、系统设计、源码、配置、模型和测试。
- 需求变更影响分析，自动列出受影响测试和证据。
- 功能安全、SOTIF、网络安全、数据和 AI 安全案例之间的接口。

当前入口：

- `config/compliance-matrix.yaml`
- `compliance/templates/requirement.yaml`
- `scripts/check-compliance.py`

### 5.2 过程与配置管理

对标 Automotive SPICE：

- SYS/SWE 需求、架构、详细设计、实现、集成和验证。
- SUP.8 配置管理、SUP.9 问题解决、SUP.10 变更管理。
- MAN.3 项目管理、MAN.5 风险管理。
- ACQ/SPL 供应商和交付物管理。
- 安全、网络安全、数据和 AI 工作产品纳入同一配置基线。

工具链要求：

- 受保护分支、强制评审、签名 tag。
- 需求、源码、BitBake、容器、模型、地图和标定统一版本化。
- 每个 release 有不可变 source manifest 和 evidence index。

### 5.3 安全开发和代码质量

本地/PR 轻量检查：

- 格式、编译警告、clang-tidy/cppcheck 或项目等价规则。
- Python lint/type/unit tests。
- secrets 扫描。
- 配置 schema、BitBake parse、容器和 systemd 静态检查。
- 接口兼容性和禁止依赖检查。

远程 CI 重型检查：

- SAST、依赖扫描、C/C++ sanitizer。
- libFuzzer/AFL++ 等模糊测试。
- CAN、SOME/IP、DDS、UDS/DoIP、OTA 和解析器协议测试。
- 二进制 hardening 和攻击面检查。

### 5.4 Yocto 与供应链

Yocto 发布流水线需要启用：

- 固定 commit、内部 source mirror 和离线构建能力。
- `create-spdx` 或等价 SBOM。
- `cve-check`、漏洞状态和修复 SLA。
- license manifest 和受限许可证门禁。
- buildhistory、软件版本、recipe checksum 和制品哈希。
- reproducible build 比较。
- SDK/eSDK、debug symbols 和对应源代码交付。
- 镜像、RAUC bundle、OCI、模型和地图签名。
- 构建来源证明和独立签名服务。

### 5.5 网络安全工程

对标 GB 44495、GB/T 40861 和 ISO/SAE 21434：

- 资产、信任边界、攻击路径和 TARA。
- Secure/Measured Boot、TPM/HSM、设备身份。
- 最小权限、SROS2/DDS Security、SELinux/AppArmor。
- 网络分区、VLAN、诊断口、调试口和生产关闭策略。
- 密钥生成、注入、轮换、吊销、销毁和审计。
- 漏洞监测、供应商通报、事件响应和车队影响分析。
- IDS/日志/告警和取证数据。
- 国密 SM2/SM3/SM4 能力以 provider/HSM 抽象接入，是否强制采用由项目适用性和密码应用方案决定。

### 5.6 OTA 和召回

对标 GB 44496、GB/T 47325、GB/T 45493、ISO 24089 和 UNECE R156：

- Software Update Management System 工作产品。
- 更新对象、依赖、兼容性、安装前置条件和资源检查。
- 系统、容器、模型、地图、标定分离更新。
- 签名、完整性、防回滚、防冻结和密钥角色隔离。
- A/B、断电、空间不足、网络中断和失败恢复。
- campaign、车辆清单、灰度、暂停、撤销和结果回传。
- 用户通知、同意和升级期间车辆状态控制。
- OTA 召回、监管备案和安装记录长期保存。

RAUC 只是设备安装器，Kanto/应用管理只是应用控制面，完整方案还需 Uptane/TUF 等价仓库安全和后台管理体系。

### 5.7 自动驾驶数据记录

对标 GB 44497：

- 将正式标准要求转成版本化 recorder data dictionary。
- 记录触发、事件窗口、采样、时间源、数据质量和状态机。
- 时间戳、完整性、防篡改、存储寿命和异常恢复。
- 标准化读取工具、访问权限、导出格式和验证用例。
- 软件、模型、地图、标定、车辆和 ODD 版本关联。
- 与普通研发数采、行车记录、诊断日志和个人信息处理明确隔离。

MCAP/rosbag2 可以作为工程存储格式，但是否满足法定字段、触发、保留和读取要求必须经过正式标准条款映射和测试确认。

### 5.8 功能安全、SOTIF 和 ADS 安全

对标 GB/T 34590、GB/T 43267、GB/T 44721、ISO 26262、ISO 21448 和 ISO/TS 5083：

- Item definition、HARA、安全目标和 ASIL 分解。
- FSC/TSC、技术安全需求和独立安全机制。
- ODD、DDT、fallback、MRM 和驾驶员/远程员职责。
- 触发条件、已知/未知不安全场景和场景覆盖。
- Safety Supervisor、安全 MCU、Command Arbiter 和 Vehicle Gateway。
- 场景仿真、回放、故障注入、HIL、封闭场地和道路测试。
- 部署后监测、事件复盘和安全案例更新。

### 5.9 AI 与具身智能安全

对标 ISO/PAS 8800，并映射 SOTIF、网络安全和数据要求：

- 模型 intended use、ODD、禁止用途和能力边界。
- 数据集来源、授权、版本、偏差和覆盖。
- 训练、转换、量化、部署和 backend 一致性。
- OOD、鲁棒性、对抗输入、幻觉、超时和降级。
- 模型、prompt、工具调用和 agent 行为审计。
- 人工确认、权限、技能白名单和确定性安全回退。
- AI 输出不能绕过车辆网关、安全监管和安全 MCU。

## 6. 发布门禁

当前定义 12 个发布门禁：

| Gate | 主要目的 |
|---|---|
| G-PROCESS | 过程裁剪、评审、配置和变更管理 |
| G-REQ-TRACE | 标准到测试的端到端追溯 |
| G-BUILD-REPRO | 锁版本、干净构建和可重复性 |
| G-SUPPLY-CHAIN | SBOM、许可证、CVE 和来源证明 |
| G-CYBER | TARA、安全实现、测试和漏洞响应 |
| G-OTA | 更新管理、签名、回滚和安装记录 |
| G-AD-RECORDER | 自动驾驶记录器数据、触发、完整性和读取 |
| G-DATA | 数据分类、最小化、出境、删除和审计 |
| G-FUSA | 功能安全生命周期和安全案例 |
| G-SOTIF | SOTIF 场景、触发条件和残余风险 |
| G-AI | 模型/数据来源、鲁棒性、回退和人工监督 |
| G-RELEASE | 独立发布审批、风险和监管材料 |

发布证据模板：`compliance/templates/release-evidence.yaml`。

D0 当前草案：`compliance/evidence/d0-qemu-scarthgap-jazzy-draft.yaml`。

任何适用 gate 为 `pending` 或 `fail` 时，不应形成量产发布。`waived` 只能用于允许豁免的内部要求，不能绕过强制国标和法规。

CI 的正式发布阶段必须使用：

```bash
./scripts/check-compliance.py \
  --release compliance/evidence/<release-id>.yaml \
  --require-closed
```

## 7. 证据包结构

建议每个 release 生成：

```text
release-evidence/<release-id>/
├── applicability/
├── requirements-trace/
├── process/
├── build/
│   ├── source-manifest
│   ├── build-manifest
│   ├── reproducibility
│   └── tool-versions
├── supply-chain/
│   ├── sbom
│   ├── licenses
│   ├── cve
│   └── provenance
├── cybersecurity/
├── ota/
├── data-compliance/
├── ad-recorder/
├── functional-safety/
├── sotif/
├── ai-safety/
├── verification/
├── regulatory-filing/
├── risks-and-waivers/
└── release-evidence.yaml
```

Git 只保存 YAML/Markdown 索引和哈希；正式报告、日志、数据和视频存储在具备权限、保留、审计和不可变策略的制品系统。

## 8. 40 GiB WSL2 下的工具分布

### 本地 WSL2

只运行轻量工具：

- 合规矩阵和 YAML schema 检查。
- 需求/追溯完整性检查。
- shell/Python/Markdown lint。
- 小型单元测试和接口兼容性测试。
- KAS composition、checkout、BitBake parse。
- 证据索引和 release manifest 生成。

### 远程 CI/构建机

承担：

- Yocto 全量构建、sstate、downloads 和双 release。
- SBOM、CVE 数据库、SAST、fuzz 和 sanitizer。
- 容器、模型、RAUC bundle 和签名。
- QEMU、SIL、场景仿真、回放和可重复构建。

### 硬件实验室

承担：

- BSP、GPU/NPU、摄像头、CAN、PTP 和 NVMe。
- HIL、故障注入、看门狗、安全 MCU 和 MRM。
- OTA 断电、存储不足、网络异常和恢复。
- 数据记录器读取、完整性和实车测试。
- 监管、认证和第三方测试机构所需测试。

这种分布既满足 40 GiB 本地安全边界，也能形成完整合规证据。

## 9. 与现有 D0-D7 路线结合

| 阶段 | 新增合规目标 |
|---|---|
| D0 | 标准矩阵、需求 ID、锁版本、SBOM/CVE、构建证明 |
| D1 | 数据字典、时间完整性、PHM、日志和记录器证据 |
| D2 | 容器权限、签名、desired state、应用回滚和审计 |
| D3 | GB 44496/GB/T 47325 OTA 测试和 SUMS 证据 |
| D4 | 数据合规、真实传感器、存储、读取和长稳测试 |
| D5 | 功能安全、SOTIF、ADS 安全、GB 44497 和 HIL |
| D6 | ISO/PAS 8800、AI safety case、agent 审计和人工监督 |
| D7 | 型式试验、准入/OTA/召回材料、生产一致性和现场监测 |

## 10. 当前成熟度

目前已经具备：

- 中国/国际标准结构化矩阵。
- 标准到发布 gate 的初始映射。
- 需求、发布证据和豁免模板。
- 合规矩阵静态检查脚本。

仍未具备：

- 正式标准全文逐条映射。
- OEM/车型/功能的适用性分析。
- HARA、TARA、SOTIF 和 AI safety case。
- 实际 SBOM/CVE、OTA、记录器、SIL/HIL 和实车证据。
- 监管备案、型式试验和第三方认证结论。

因此当前状态是“合规工具链骨架”，不能称为“已满足国标”。

## 11. 下一步顺序

1. 由法规和认证人员确认三项强制国标正式全文与适用车型。
2. 创建首个 `base/qemuarm64` 发布证据索引。
3. 为 D0 建立 G-REQ-TRACE、G-BUILD-REPRO、G-SUPPLY-CHAIN 的最小证据。
4. 为 D1 Vehicle Data Spine 建立 GB 44497 数据字典占位和测试接口。
5. 在远程 CI 实现 Yocto SBOM、CVE、许可证和 provenance。
6. 在 D3 前完成 GB 44496 和 GB/T 47325 条款级 OTA 测试矩阵。
7. 在 L4 实车前完成 HARA、TARA、SOTIF、ISO/TS 5083 和安全 MCU 边界评审。

## 12. 官方来源

- 国家标准全文公开系统：<https://openstd.samr.gov.cn/>
- 工信部三项汽车强制国标发布说明：<https://www.miit.gov.cn/>
- 国家网信办《汽车数据安全管理若干规定（试行）》：<https://www.cac.gov.cn/>
- 市场监管总局 OTA 召回和标准信息：<https://www.samr.gov.cn/>
- ISO standards：<https://www.iso.org/standards.html>
- AUTOSAR standards：<https://www.autosar.org/standards>
- Automotive SPICE：<https://www.automotivespice.com/>
- Eclipse S-CORE：<https://eclipse-score.github.io/score/main/>
