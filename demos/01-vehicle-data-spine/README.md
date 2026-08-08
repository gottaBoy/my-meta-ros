# Demo 01: Vehicle Data Spine

状态：设计完成，等待 D0 QEMU 构建基线。

这是第一个最小有价值 Demo，用于同时验证：

- Yocto Scarthgap + ROS 2 Jazzy 可重复镜像。
- systemd 执行管理。
- ROS 2 状态和通信。
- 平台健康管理和故障降级。
- rosbag2/MCAP 数据记录与 metadata。
- AUTOSAR Adaptive-inspired Execution、State、PHM、Log/Trace 能力。

## 组件

| 组件 | 职责 |
|---|---|
| `demo-vehicle-sensor` | 发布速度、方向盘转角、IMU 和时间质量 |
| `demo-mode-manager` | 管理 Startup、Running、Degraded、Shutdown |
| `demo-health-manager` | 监控 heartbeat/deadline，触发降级 |
| `demo-recording-manager` | 按 profile 录制 MCAP 并生成 metadata |

## 实施顺序

1. D0 先完成 kas checkout 和 BitBake parse。
2. 在 40 GiB guard 允许时构建并启动 `my-autodrive-base-image`；否则转移到外置盘或远程构建机。
3. 在 QEMU 中验证 ROS 2 Jazzy publisher/subscriber。
4. 增加四个 Demo 组件及其 BitBake recipes。
5. 增加 systemd unit 和启动顺序。
6. 增加十分钟录制测试。
7. 增加节点崩溃、超时和恢复测试。
8. 将测试接入 QEMU CI。

## 完成定义

- QEMU 无 KVM 时仍可启动并执行测试。
- 所有节点状态可查询，故障可观测。
- MCAP 数据和 metadata 可在主机侧解析。
- 终止 sensor 节点后系统进入 Degraded，并按策略恢复。
- 镜像、SBOM、许可证和测试报告具有同一 release ID。
