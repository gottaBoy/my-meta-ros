# Requirements and traceability

建议按以下层级建立需求：

```text
REG-*   法规和国家标准要求
SYS-*   整车/系统需求
PLT-*   Yocto/平台服务需求
DATA-*  数采和数据合规需求
AD-*    自动驾驶功能需求
SAFE-*  功能安全/SOTIF需求
CYB-*   网络安全需求
OTA-*   软件升级需求
AI-*    AI与具身智能需求
TEST-*  验证和确认需求
```

每个需求文件应基于 `compliance/templates/requirement.yaml`，并通过稳定 ID 建立双向追溯。
