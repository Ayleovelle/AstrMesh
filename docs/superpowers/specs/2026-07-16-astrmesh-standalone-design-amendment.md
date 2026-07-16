# AstrMesh 独立项目设计修订 v0.3

- 状态：已批准方向修订
- 日期：2026-07-16
- 用途：Yanvo 离线协作、可靠传输与确定性演练技术储备
- 基础规格：2026-07-16-astrmesh-complete-product-design.md（v0.2）

> 本修订由用户“无需做成插件，直接做成项目，给 Yanvo 做技术储备”的裁决触发。凡 v0.2 中涉及 AstrBot 插件、AstrBot 身份、AstrBot 通知、AstrBot WebUI 入口或插件生命周期的要求，均以本文为准；MeshCAP、Sidecar、Lab、EventGrid、Terminal Agent、DBJD P1 Gate 和安全语义继续有效。

## 1. 新定位

AstrMesh 是一个独立运行的本地优先项目，不再是 AstrBot 插件，也不以任何 Bot 框架作为运行前提。

首要交付价值保持不变：

~~~text
RESOURCE_LOW
→ 审核与发布
→ 持久 Outbox
→ MeshCAP / Sidecar
→ Lab 或 Meshtastic
→ Terminal 确认与人员回执
→ 任务闭环
→ CLEAR
→ 恢复对账
~~~

面向 Yanvo 的技术储备包括：

1. 可移植的结构化低带宽事件契约。
2. 至少一次投递、幂等、墓碑和重启恢复实现。
3. 确定性虚拟时钟、故障注入、trace 和回放。
4. 现场 Terminal Agent 的离线收件箱和 proposal 状态机。
5. 可直接运行和演示的 EventGrid WebUI。
6. 可供后续 Yanvo 产品、服务或 Bot 适配器调用的版本化 API。

## 2. 独立部署架构

P0 由两个独立进程和两个数据目录构成：

~~~text
AstrMesh Runtime
  ├─ EventGrid 领域账本
  ├─ Sidecar 传输账本
  ├─ Lab / Meshtastic Transport
  ├─ 内建身份、权限与审计
  ├─ NotificationIntent 与站内通知
  ├─ Runtime API
  └─ EventGrid WebUI

Terminal Agent
  ├─ Terminal 本地账本
  ├─ 现场设备与 actor 绑定
  ├─ Terminal API
  └─ Terminal WebUI
~~~

Runtime 和 Terminal 使用不同数据库、密钥域和进程。EventGrid 与 Sidecar 仍在同一个 Runtime 数据库中保持逻辑账本分离，不共享事务所有权。

## 3. 替代 AstrBot 的内建能力

### 3.1 身份与权限

- P0 提供本地 actor、角色、区域、动作和环境四维授权。
- 初次启动生成一次性 bootstrap 凭证；完成管理员创建后立即失效。
- 浏览器使用服务端会话和 HttpOnly/SameSite Cookie。
- 所有 mutation 使用 CSRF token、Origin 校验、幂等键和 base revision。
- 系统管理员不默认拥有事件发布权；发布、设备配置和任务调度继续分离。
- 默认只监听 loopback。开放到局域网必须使用显式部署 profile、TLS 终止和可信代理配置。
- 后续可增加 OIDC 或 Yanvo 身份适配器，但不进入 P0。

### 3.2 WebUI

- EventGrid WebUI 由 Runtime 直接提供，不经过插件 Page bridge。
- 五个页面保持：总览、事件台、现场、Lab、设置。
- Terminal WebUI 由 Terminal Agent 直接提供。
- 前端只消费版本化 Runtime/Terminal API，不读数据库、不构造传输事实。
- 无线 ACK、终端确认、人员 Receipt 和 Task 状态永久分层。

### 3.3 通知

- Runtime 持有唯一 NotificationIntent 队列。
- P0 提供站内通知中心、未读计数和审计时间线。
- 对外通知通过 NotificationSink Port 扩展；P0 可提供关闭状态和本地 webhook 测试适配器，但不绑定 AstrBot、QQ、Telegram 等平台。
- 无线 ACK 永远不产生人员通知。
- 通知失败不阻塞业务事实、Sidecar 队列或人员回执。

### 3.4 API

- Runtime API 是独立公开边界，使用版本化路径和 OpenAPI 快照。
- API 只暴露白名单资源与命令，不提供任意方法/路径代理。
- 实例密钥、MeshCAP 密钥、串口句柄和数据库路径不得返回浏览器。
- 未来适配器只能通过 API 或 NotificationSink Port 集成，禁止 import Runtime 内部模块或读取主库。

## 4. 仓库结构修订

删除 v0.2 中的插件目录和插件市场产物要求。P0 仓库使用：

~~~text
src/astrmesh/
  auth/
  notifications/
  runtime/
  eventgrid/
  sidecar/
  meshcap/
  transport/
  lab/
  terminal/
  evidence/
web/eventgrid/
web/terminal/
~~~

不创建：

~~~text
plugins/astrbot_plugin_astrmesh/
metadata.yaml
_conf_schema.json
AstrBot Star 类
AstrBot Page bridge
AstrBot 插件通知 worker
~~~

## 5. 里程碑修订

G0、P0.1 和 P0.2 的业务与可靠性范围不变。

原 P0.3“ AstrBot 与真机候选版”替换为：

### P0.3：独立 Web 与真机候选版

- 内建 actor、角色、区域和动作授权。
- Runtime/Terminal 会话、CSRF、Origin 和速率限制。
- EventGrid 五页与 Terminal 五个紧凑视图。
- NotificationIntent、站内通知和 NotificationSink Port。
- 设备 A 作为 Sidecar 网关，设备 B 作为 Terminal Agent 现场节点。
- 两台真实设备按固定 A/B 拓扑复跑。
- 十分钟零硬件演示、真机复跑和完整验收报告。

## 6. 验收修订

删除以下 P0 证据：

- ASTRBOT-E2E-001
- 插件重载
- 群身份映射
- 会话 UMO
- 插件主动通知

新增：

| Test ID | 覆盖 | 必需证据 |
|---|---|---|
| WEB-AUTH-E2E-001 | bootstrap、本地 actor、四维授权、会话、CSRF、Origin、限流 | 权限矩阵、攻击用例、桌面/移动会话流程、重启后授权投影 |
| NOTIFICATION-E2E-001 | NotificationIntent、站内通知、Sink 失败与重试 | 单 correlation id 时间线、至少一次投递、失败不阻塞业务 |
| RUNTIME-RESTART-001 | Runtime Web/API 重启 | 会话失效策略、业务事实/队列不丢、通知恢复 |

LAB-E2E-001 的 correlation id 起点由“AstrBot actor/权限”改为“Runtime actor/权限”。

P0 完成条件中的“AstrBot 重载不丢 Sidecar 队列和业务事实”改为：

> Runtime Web/API 层重启不丢 EventGrid 事实、Sidecar 队列、Terminal proposal 或 NotificationIntent；数据库不可写时所有权威写入 fail closed。

## 7. P1 与未来适配

DBJD 仍是 P1 Beta Connector，Entry Gate 不变。它只消费/投递公开契约，不形成第四套产品。

AstrBot、其他 Bot、Yanvo 业务系统、Webhook、OIDC 或消息平台以后都属于可选适配器。任何适配器必须：

- 只使用版本化 API/Port；
- 不拥有业务主账本或传输队列；
- 不改变 ACK、Receipt、Task 和 CLEAR 的语义；
- 故障时不阻塞 AstrMesh 主链路。

## 8. 决策结论

AstrMesh P0 从“插件承载的产品”调整为“可独立运行的参考产品与技术底座”。这会减少宿主版本、插件重载、Page bridge 和群身份映射风险，同时让 Yanvo 能直接复用领域内核、可靠性机制、仿真环境和前端工作台。

本修订不降低 G0、真机、故障恢复、安全或语义验收门槛，也不把内部技术储备解释为正式救灾系统。
