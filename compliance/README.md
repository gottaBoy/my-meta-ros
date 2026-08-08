# Compliance evidence workspace

该目录用于保存“标准/法规要求 → 系统需求 → 设计 → 实现 → 测试 → 发布证据”的可追溯资料。

它用于支持合规工程，不代表产品已经通过认证、型式试验或监管审查。

## 目录

- `requirements/`：标准适用性、项目需求和追溯规则。
- `templates/`：需求、发布证据和豁免模板。
- `evidence/`：发布时生成或归档的证据索引；大型报告应存储在受控制品库。
- `waivers/`：未关闭问题、风险接受和临时豁免。

## 基本规则

1. 只引用合法获取的标准全文，不把征求意见稿当最终条款。
2. 每个要求使用稳定 ID，不以文档页码代替要求 ID。
3. 每个要求至少关联设计、实现、验证方法和结果。
4. 证据必须记录工具版本、输入、环境、时间和审批人。
5. 大型二进制、扫描数据库、仿真结果和视频不提交 Git，只提交摘要、哈希和制品地址。
6. 强制国标的条款映射必须经过法规/认证团队和测试机构复核。

结构检查：

```bash
./scripts/check-compliance.py \
  --release compliance/evidence/d0-qemu-scarthgap-jazzy-draft.yaml
```

正式发布门禁使用严格模式；任何 pending/fail 或未审批状态都会失败：

```bash
./scripts/check-compliance.py \
  --release compliance/evidence/<release-id>.yaml \
  --require-closed
```
