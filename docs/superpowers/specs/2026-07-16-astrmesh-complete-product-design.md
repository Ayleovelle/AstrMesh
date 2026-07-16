# AstrMesh 产品与系统联合设计 v0.2

- 状态：完整设计评审稿
- 日期：2026-07-16
- 首发产品：EventGrid 驱动的离线事件闭环纵切
- 首发范围：P0
- 外部适配：DBJD Connector，P1 Beta
- 事实基线：用户提供的《AstrMesh 产品设计文档 v0.1》及 2026-07-15 DBJD 基线说明

> 本文把产品、交互、领域状态、低带宽协议、Sidecar、Lab、AstrBot 插件、Connector、安全、验证和发布门槛统一为一份规格。它不把 AstrMesh 定义为正式救灾系统，也不承诺无线链路能够确保送达。

## 0. 最终裁决

AstrMesh 采用以下混合路线：

> EventGrid 决定为什么做以及如何验收；MeshCAP 和 Sidecar 决定链路是否真实成立；Lab 决定证据能否复现；DBJD 只在公开契约成熟后放大传播价值。

产品优先级与工程先后不是同一件事：

- 产品优先级：EventGrid 是 P0 牵引应用，先证明日常资源事件能够闭环。
- 工程先后：先冻结不变量和测试向量，再打通最薄纵切，再补齐故障恢复，最后接真实硬件。
- DBJD：P0 只设计公开契约、固定样例和契约测试；正式运行时 Connector 进入 P1。

P0 不是先做 EventGrid 页面。P0 是以下链路在没有 DBJD、没有互联网、没有真实硬件时也能工作，并能用相同场景在两台真实节点上复跑：

```text
本地 RESOURCE_LOW
→ 审核与发布
→ MeshCAP 单帧编译
→ Sidecar 持久入队
→ Lab / Meshtastic / Terminal Agent 发送与接收
→ 终端应用确认
→ 人员结构化回执
→ 任务认领与完成
→ 来源侧 CLEAR
→ 恢复同步与对账
```

## 1. 产品定义

### 1.1 一句话定位

AstrMesh 是面向校园、社区、园区和活动现场的离线事件协作与演练平台：它把互联网侧或本地创建的结构化事件送过网络断点，把现场回执、需求和任务进展带回 AstrBot，并在恢复联网后给出可解释的对账结果。

### 1.2 核心价值

AstrMesh 解决的不是“能不能发一条 LoRa 消息”，而是五个连续问题：

1. 事件是否有稳定身份、来源、修订和有效期。
2. 低带宽传播是否可认证、可去重、可重试。
3. 链路 ACK、终端接收和人员行为是否被正确区分。
4. 现场需求是否能进入任务认领、执行和完成闭环。
5. 重复、乱序、断网和重启后，系统是否能解释发生了什么并收敛到最新事实。

### 1.3 产品边界

AstrMesh 是辅助通信与演练链路，不替代：

- 政府预警、应急广播或官方灾情平台。
- 卫星通信、紧急呼救或专业救援调度。
- 医疗、消防、公安等专业处置系统。
- 对人员安全、救援受理或消息必达的权威判断。

禁止使用以下宣传或界面文案：

- “确保送达”
- “官方救灾系统”
- “已获救”
- “救援已受理”
- “实时灾情地图”
- “无线 ACK = 人员已读”

## 2. 设计原则与不变量

以下规则高于局部页面便利和演示效果：

1. 事实不猜测：缺失字段保持空值，禁止由 LLM 补全、归因或判断风险。
2. 来源不改写：规范化、压缩和人工核实都不能覆盖原始来源事实。
3. 状态不折叠：业务状态、投递事实、终端确认、人员回执和任务状态独立建模。
4. 至少一次传输：允许重复投递，通过幂等归并收敛；不宣称 exactly-once。
5. 最新修订优先：旧修订可以补历史，但永远不能回滚当前态。
6. 终态不复活：同一事件在 `CANCEL` 或 `CLEAR` 后不得由迟到帧重新激活。
7. 过期不是解除：自然过期是本地派生态，不生成权威 `CLEAR`。
8. 任务不篡改事件：任务完成不自动等价为来源事件解除。
9. 真实事件人工确认：自动下发仅允许明确隔离的 `DRILL` 频道。
10. Demo 不走捷径：Lab 与真实硬件实现同一个 Transport Port，禁止演示专用业务通道。

## 3. 三种路线的取舍

| 路线 | 主要收益 | 主要代价 | 典型失败模式 | 采纳方式 |
|---|---|---|---|---|
| 协议 / Sidecar 内核优先 | 最早消减帧预算、认证、重试和恢复风险 | 容易长期停留在基础设施，缺少用户闭环 | 协议完成但任务无法闭环；把 ACK 当结果 | 采纳其不变量、持久化和 Lab 证据要求 |
| EventGrid 应用纵切优先 | 最快验证用户价值与北极星指标 | 同时碰多个模块，容易被误解为 UI 优先 | 假数据、内存队列、绕过 Sidecar | 作为 P0 主路线，但纵切必须经过真实模块边界 |
| DBJD / Connector 演示优先 | 传播叙事强，能展示跨网络断点 | 外部依赖、安全和语义风险最高 | 拼接内部 API、猜字段、真实事件自动扩散 | 只提前冻结契约与样例，运行时接入延后到 P1 |

### 3.1 不能同时兼得的选择

| 冲突 | 选择 |
|---|---|
| 单帧低带宽 vs. 完整长文本 | 选择结构化码表和确定性压缩；完整原文留在 EventGrid |
| exactly-once vs. 断续网络下的可实现性 | 选择至少一次投递、幂等和墓碑 |
| 真实预警速度 vs. 人工安全审核 | 真实事件逐修订人工确认；DRILL 才能按策略自动下发 |
| 简单“已送达”状态 vs. 语义正确 | 选择多条独立状态轴 |
| 快速删除历史 vs. 防止旧事件复活 | 保留最小墓碑和审计事实，正文再按策略清理 |
| 独立微服务边界 vs. P0 运维简单 | 逻辑账本分离，P0 物理同机同运行时 |
| 最快可见 Demo vs. 可复现证据 | 界面可以薄，但不绕过持久队列、归并器和 Lab |

## 4. 目标用户、角色与权限

### 4.1 目标用户

- Meshtastic 玩家和节点维护者。
- 校园社团、活动组织者和园区值班团队。
- 社区志愿团队和弱网演练组织者。
- 需要在 AstrBot 中管理群身份、通知和演练记录的管理员。

### 4.2 角色

| 角色 | 允许 | 默认禁止 |
|---|---|---|
| 系统管理员 | 配置 Sidecar、区域码表、设备、密钥、角色、保留策略 | 默认不拥有事件发布权 |
| 值班员 | 审核、发布、更新、`CANCEL`、`CLEAR`、创建和调度任务、处理冲突 | 修改来源原文、绕过真实事件确认 |
| 现场成员 | 查看所属区域、提交 `SEEN/SAFE/NEED`、现场未核实上报、认领和更新任务 | 改变来源事件、配置设备和密钥 |
| 审计员 | 只读时间线、对账结果、配置变更和导出 | 任何写操作 |

### 4.3 权限模型

权限由四个维度共同决定：AstrBot 身份或群组、区域、动作、运行环境。

- 默认拒绝，服务端强制，不依赖前端隐藏按钮。
- 发布权、设备配置权和任务调度权分离。
- Lab 与生产数据、角色和密钥隔离。
- 真实外部事件的每个新修订都需要具备审核能力的值班员显式预览并确认。
- P1 增加 Connector 审核能力，但不新增“超级角色”。

## 5. 黄金用户旅程

### 5.1 P0 日常场景：B 区饮水点断供

1. 值班员创建本地 `RESOURCE_LOW`，或现场成员提交“现场上报·未经核实”。
2. 若来自现场，值班员核实后创建来源明确的新事件；原始未核实记录永久保留，不被覆盖。
3. EventGrid 生成 `CREATE r1`，显示区域、有效期、来源和编译预览。
4. 发布后，业务事实与持久投递意图在同一事务中提交。
5. MeshCAP 编译单帧；Sidecar 入队并经 Lab 或真实网关发送。
6. 页面分别显示网关发送、无线 ACK 和终端应用确认。
7. 现场成员在 Terminal Agent 中提交 `SEEN` 或 `NEED`。只有经协调端接受的此类 proposal 产生人员回执。
8. 值班员创建补水任务；现场成员在两次主要操作内发起认领。
9. 离线认领先显示“等待协调端确认”；单网关协调端确认唯一负责人。
10. 现场成员更新并完成任务。任务完成不自动解除事件。
11. 值班员核实后发布 `CLEAR rN`。
12. 网络恢复后对账，重复被忽略、旧修订不复活、所有事实进入统一时间线。

### 5.2 P1 演练场景：DBJD DRILL

1. DBJD 在来源侧完成采集、去重和融合，生成 `NormalizedEvent v1`。
2. 异步 HMAC webhook 投递到本机 Connector Inbox；DBJD 不等待 AstrMesh 下游处理。
3. EventGrid 展示已验证来源、地区、修订、TTL、DRILL 标识和原始链接。
4. 值班员审核确定性压缩结果；只有配置的 DRILL 频道可按策略自动确认。
5. Mesh 下发 `CREATE/UPDATE/CLEAR`，节点返回终端确认和人员回执。
6. 网络恢复后，EventGrid 和 AstrBot 同步对账结果。

### 5.3 十分钟零硬件演示

| 时间 | 操作与证据 |
|---|---|
| 0–1 分钟 | 启动“饮水点断供”场景和 6 个虚拟节点，记录固定 seed |
| 1–3 分钟 | 发布 `RESOURCE_LOW`，观察编译、入队和发送 |
| 3–4 分钟 | 注入丢包、断网和一个节点离线 |
| 4–6 分钟 | 展示无线 ACK 与人员回执分离，完成任务认领 |
| 6–7 分钟 | 强制重启 Sidecar，证明持久队列和事实日志恢复 |
| 7–8 分钟 | 离线完成任务并由值班员产生 `CLEAR` |
| 8–9 分钟 | 恢复网络 |
| 9–10 分钟 | 对账并证明重复被去重、旧修订未复活、任务和回执未丢失 |

演示入口属于 Lab。产品首屏不是营销页，也不使用教学弹窗代替真实操作。

## 6. 范围与版本

### 6.1 P0：证明 AstrMesh 自身成立

- 单区域、一个 Sidecar 协调端网关；网关通过一条 USB/串口连接 Meshtastic 设备。
- 一个参考 Terminal Agent，通过另一条 USB/串口连接一台现场 Meshtastic 设备；不使用 BLE。
- Lab Transport 与 6 个模拟节点。
- `MeshCAP wire-v0` 单帧消息。
- `RESOURCE_LOW` 完整业务闭环。
- `SEEN/SAFE/NEED` 结构化人员回执。
- 单任务创建、认领、进度和完成。
- 事件修订、TTL、认证、去重、墓碑和重启恢复。
- 总览、事件台、现场、Lab、设置五个工作页面。
- AstrBot 群身份、区域权限、通知、会话映射和 WebUI 入口。
- 十分钟零硬件演示。
- 两台真实节点复跑同一确定性场景。
- DBJD 仅保留契约样例和测试夹具，不进入运行依赖。

### 6.2 P1 Beta：DBJD 官方适配器

- 一个白名单来源。
- 一个地区。
- 一种灾种。
- 已发布并可做契约测试的 `NormalizedEventSink v1`。
- HMAC、重放防护、幂等、死信和旁路告警。
- 真实事件逐修订人工确认。
- 自动下发仅限隔离的 DRILL 频道。

### 6.3 延后候选，不构成承诺

- BLE、MQTT、多网关。
- 多来源、多地区、多灾种。
- Connector SDK。
- 长文本分片。
- 联邦同步和跨站点冲突解决。
- 精确地图。
- 更复杂的节点摘要式对账。

### 6.4 永久排除，除非重新做产品与安全评审

- LLM 风险判断或事实补全。
- 自动救援决策。
- 真实预警全自动扩散。
- “确保送达”或人员安全保证。

## 7. 总体架构

```mermaid
flowchart LR
    DBJD["DBJD / 其他来源（P1）"] -->|"NormalizedEvent v1 + HMAC"| Inbox["Connector Inbox"]
    Operator["值班员 / 现场成员"] --> Plugin["AstrBot 插件与 EventGrid WebUI"]
    Plugin -->|"身份、权限、命令"| Domain["EventGrid 领域模块"]
    Inbox -->|"待审核事实"| Domain
    Domain --> BusinessLedger["业务事实账本"]
    BusinessLedger --> Outbox["持久 Outbox"]
    Outbox --> Compiler["MeshCAP Compiler"]
    Compiler --> TransportLedger["Sidecar 传输账本与队列"]
    TransportLedger --> Port["Transport Port"]
    Port --> Lab["Lab Transport / 6 虚拟节点"]
    Port <--> Mesh["Meshtastic 无线链路 / 单网关"]
    Mesh <--> Terminal["MeshCAP Terminal Agent / 现场节点"]
    Lab --> Inbound["入站帧校验与去重"]
    Mesh --> Inbound
    Inbound --> TransportLedger
    TransportLedger -->|"终端确认、回执、任务结果"| Domain
    Domain --> Plugin
```

### 7.1 模块职责

| 模块 | 拥有 | 明确禁止 |
|---|---|---|
| MeshCAP | 线协议、确定性编码、认证字段、TTL、对象标识、帧级去重 | DBJD 语义、群身份、任务业务规则 |
| AstrMesh Sidecar | 持久队列、重试、串口和设备生命周期、传输事实、入站校验 | 认定人员已读、审核真实事件、修改业务事实 |
| AstrMesh Lab | 虚拟时钟、固定 seed、故障注入、节点模拟、trace、回放 | 独立的业务捷径或另一套协议 |
| MeshCAP Terminal Agent | 现场事件收件箱、终端持久状态、应用确认、人员动作 proposal、设备身份与密钥 | 生成权威事件修订、把本地按钮动作直接认定为协调端已接受 |
| EventGrid | 事件修订、来源、区域、人员回执、任务、审核、业务时间线 | 直接操作串口、把 ACK 解释成人员行为 |
| AstrBot 插件 | 群身份、权限、通知、会话映射、WebUI 和本机 API 代理 | 业务主账本、传输队列、DBJD 内部数据读取 |
| Connector | 来源适配、确定性字段映射、公开契约投递 | 猜测字段、直接发无线帧、阻塞来源主流程 |
| DBJD | 来源采集、融合、去重、来源修订 | 等待 AstrMesh 下游完成、依赖 AstrMesh 业务状态 |

### 7.2 依赖方向

- Connector 只依赖公开 Ingress 契约。
- EventGrid 只依赖稳定的 Sidecar Control/Transport 契约。
- Sidecar 依赖 MeshCAP 和 Transport Port，不依赖 AstrBot 或 DBJD。
- Lab Transport 与 Meshtastic Transport 实现同一个 Port。
- Terminal Agent 只实现 wire-v0 终端状态机和现场操作，不拥有事件或任务的权威 revision。
- AstrBot 插件只通过本机公开接口访问 EventGrid/Sidecar，不读数据库、不持有串口句柄。
- `get_registered_star()` 仅用于软依赖探测与状态展示，不承载数据流。

### 7.3 P0 部署裁决

P0 采用“逻辑分层、物理同机”：

- EventGrid 领域模块和 Sidecar 传输模块运行在同一个本地 AstrMesh Runtime 中。
- 使用一个本地数据库文件保存两个逻辑账本：业务事实账本和传输事实账本。
- 各模块只通过命令、事件和 Outbox/Inbox 交互，禁止跨模块直接查询对方表。
- AstrBot 插件通过 loopback 接口代理 WebUI 请求，并执行 AstrBot 身份映射。
- Runtime 保存来自 AstrBot 的版本化授权投影；插件不是入站帧授权的在线依赖。
- AstrBot 停止时，Runtime、Mesh 队列和现场回执继续工作；通知在插件恢复后补发。

这个部署保留清晰边界，又避免 P0 引入多进程、多数据库和网络分布式事务。只有出现明确的独立扩缩、隔离或运维需求时，才评审拆分部署。

### 7.4 P0 Terminal Agent 裁决

P0 的真实现场终端不是裸 Meshtastic 固件。它由一个参考 Terminal Agent 与一台通过 USB/串口连接的 Meshtastic 设备组成：

- Terminal Agent 运行在现场主机上，提供本地离线事件收件箱、回执和任务操作面。
- 本地持久化保存 EventHead 投影、待确认操作、重放窗口、设备 epoch 和密钥元数据。
- 每个 P0 终端预配置一个设备身份、区域和 actor 映射；设备身份可认证，不能据此声称已强验证真实操作者本人。
- 现场动作先生成 proposal，直到收到协调端应用级结果才显示为已接受。
- P0 采用手动升级和管理员预配置；远程升级、BLE 客户端和多用户登录延后。
- 两台真机验收必须包含宿主 Terminal Agent。只连接两台无线设备时，验收只能声明字节级互操作，不能声明人员闭环。

真机拓扑固定为两台 Meshtastic 设备：设备 A 作为协调端网关，由 Sidecar 宿主通过 USB/串口管理；设备 B 作为现场节点，由 Terminal Agent 宿主通过 USB/串口管理。只有设备 B 运行 Terminal Agent；设备 A 的应用职责由 AstrMesh Runtime/Sidecar 承担。P0 不要求第三台无线设备。

## 8. 四层契约与数据模型

四层契约必须独立版本化，不创建万能 `EventEnvelope`：

1. Connector `NormalizedEvent v1`
2. EventGrid `CanonicalEventRevision`
3. `MeshCAP wire-v0`
4. Sidecar Control/Observation Contract

### 8.1 Connector `NormalizedEvent v1`

公共负载字段固定为：

```text
schema_version, event_id, source_id, source_org, category,
operation, revision, severity, area, issued_at, effective_at,
expires_at, title, short_text, drill, source_url, raw_hash
```

规则：

- `operation` 只允许 `CREATE/UPDATE/CANCEL/CLEAR`。
- 每个修订是可独立解释的完整快照，不是 patch。
- `(source_id, event_id)` 是稳定来源键；`source_org` 是可变显示元数据，不参与身份。
- `revision` 是来源持久化的单调递增正整数。
- 时间统一传 UTC；显示时转换到用户时区。
- 缺失字段为 `null`，不得补写猜测值。
- `raw_hash` 用于来源溯源，不承担认证，也不单独决定事件身份。
- 同一来源键和 revision 的确定性规范化哈希用于幂等与冲突检测。
- Connector 为 `source_id` 加稳定命名空间，防止不同来源实例发生身份碰撞。

Webhook 认证元数据位于传输层，包含 `key_id`、时间戳、nonce、body hash 和签名，不污染业务负载。

#### 字段接收与发布规则

“允许保存空值”不等于“允许发布到无线链路”：

| 字段组 | 可接收/存储 | 可进入人工审核 | 可发布 |
|---|---|---|---|
| `schema_version` | 仅支持版本进入 Normalized 存储；未知版本只存原始隔离记录 | 否 | 否 |
| `source_id/event_id/operation/revision` | 任一缺失都进入原始隔离，不生成 Canonical revision | 否 | 否 |
| `source_org/source_url` | 可为 null，原样保存 | 是，明确显示缺失 | 是；来源显示不得伪造组织名 |
| `category` | 可保存 null | 是 | 必须能无歧义映射到冻结码表，否则阻断 |
| `severity` | 可保存 null | 是 | 需要来源值或单独审计的 `dispatch_severity`；后者不得改写来源字段 |
| `area` | 可保存 null | 是 | 必须映射到已配置区域，否则阻断 |
| `issued_at/effective_at` | 可保存 null | 是 | P0/P1 发布必须有明确来源时间；不得用接收时间冒充 |
| `expires_at` | 可保存 null | 是 | 必须有来源值或值班员单独设置的 `dispatch_expires_at`；UI 必须区分两者 |
| `title/short_text` | 可分别为 null | 至少一个可读字段才进入审核 | 至少一个可确定性编码，否则阻断 |
| `drill` | 缺失时隔离 | 否 | 必须显式为 true/false；禁止默认 false |
| `raw_hash` | P1 缺失时隔离 | 否 | P1 必须存在 |

Wire 边界同样 fail closed：revision 超出冻结范围、稳定短 id 空间耗尽或碰撞、未知码表/profile、身份字段超长时均阻断发布，禁止回绕、截断身份或截断 revision。稳定短 id 由协调端持久分配并做全局碰撞检查，不使用无检测的截断哈希。

### 8.2 `CanonicalEventRevision`

内部事件修订只追加、不覆盖，至少包含：

- `canonical_event_id`
- `source_id + event_id`
- `revision + operation`
- 完整业务快照
- 来源类别：已验证来源 / 本地管理员 / 现场未核实
- `drill`
- 原始时间、接收时间、审核时间和发布时间
- `raw_hash` 与规范化哈希
- 认证结果、审核 actor 和审核结论
- 区域码表版本和 wire 编译 profile

### 8.3 `EventHead`

`EventHead` 是可重建的当前态视图，指向最高有效修订，并记录：

- 当前业务状态。
- 当前修订和 operation。
- 是否存在修订缺口。
- 是否发生同修订异内容冲突。
- 本地派生的过期状态。
- 当前目标区域和投递策略。

删除物化视图后，必须能从修订日志重建相同结果。

### 8.4 `DeliveryJob` 与 `DeliveryAttempt`

- Job 表示“某事件修订面向某区域或节点的持久投递意图”。
- Attempt 表示一次具体编译、网关发送或重试。
- 每次 Attempt 记录编译摘要、目标、网关、开始时间、发送时间、传输结果、无线 ACK、错误分类。
- 无线 ACK 存为 `transport_ack_observed` 观测，并记录 scope、target、packet id、固件/profile；未知范围显式保存为 unknown。
- Attempt 只能增加传输事实，绝不能反写事件业务状态。
- 更新修订可以淘汰尚未发送的旧 Job；已经发送的旧修订仍保留审计记录。
- `CANCEL/CLEAR` 优先于旧 `CREATE/UPDATE`，但不删除历史。

### 8.5 `Receipt`

Receipt 只表示 EventGrid 已持久接受的人员结构化观察。P0 不对同一 Receipt 做原位 revision 更新；每次新观察都是不可变事实：

- 稳定 `receipt_id`、来源 `proposal_id`、`receipt_operation=OBSERVE/CORRECT/RETRACT`，以及可选 `supersedes_receipt_id`。
- 引用 `canonical_event_id` 和人员当时所见的事件 revision。
- 人员身份、节点身份、所属区域、授权投影 revision。
- `SEEN/SAFE/NEED`；SAFE 只表示该人员在该时刻的自述，不表示获救或持续安全。
- P0 的 NEED 只包含结构化需求码；自由文本仅保存在本地工作记录，不进入 wire-v0。
- 现场设备时间、网关接收时间、协调端接受时间和时间可信度。

更正、状态变化和撤回使用新 Receipt：

- `OBSERVE` 创建新的时间点观察，不带 `supersedes_receipt_id`。
- 人员从 SAFE 变为 NEED 或从 NEED 变为 SAFE 时提交新的 `OBSERVE`，不改写旧事实。
- `CORRECT` 必须引用同一 actor、事件链下的 `supersedes_receipt_id`，并携带修正后的类型/需求码；旧记录保留审计，但不再作为当前展示和指标事实。
- `RETRACT` 必须引用同一 actor 的 `supersedes_receipt_id`，不携带 SEEN/SAFE/NEED 或需求码；它只撤回当前指标效力，不删除历史。
- 值班员不能伪装成员发出 RETRACT；认证、越权或数据质量问题使用独立审计失效记录。
- 相同 proposal id + 相同规范化内容返回原 Receipt/ACTION_RESULT。
- 相同 proposal id + 不同内容进入冲突，不产生 Receipt。
- 引用旧事件 revision、在 `expired_now=true` 后或在 CLEAR/CANCEL 后到达的观察可以保存为迟到记录，但不计入有效覆盖。

有效 Receipt 必须同时满足：`receipt_operation` 为 OBSERVE/CORRECT、应用认证和授权通过、proposal 幂等无冲突、引用评估所需的最新有效事件 revision、在该 revision 的有效窗口内被协调端持久接受、需求码合法、且未被后续 CORRECT/RETRACT 取代。无线 ACK、终端应用确认和后台推断都不得生成 Receipt。

### 8.6 `Task`

Task 是独立 revision 流，引用创建任务时的事件修订：

- 状态：`OPEN/CLAIMED/IN_PROGRESS/COMPLETED/CANCELLED`。
- 认领请求离线时是 proposal；协调端确认前只显示“认领待确认”。
- 每个 proposal 包含稳定 `proposal_id`、`base_task_revision`、actor、device 和动作。
- 只有 EventGrid 协调端可以通过 CAS 生成权威 TaskRevision；终端不能自行分配任务 revision。
- P0 单网关协调端用条件更新接受唯一负责人。
- 并发认领按协调端首次持久接收时间裁决；同一持久批次以稳定 actor id 决胜。
- 未获确认的认领保留审计记录，并提示转派或重新认领。
- 陈旧 base revision、越权 actor、非当前负责人提交的开始/完成命令只作为拒绝或现场观察记录，不改变 TaskHead。
- 重复 proposal id 返回相同 `ACTION_RESULT`；确认超时不改变任务权威状态。
- 任务完成不自动生成 `CLEAR`。

任务状态转移固定为：

| 当前状态 | 命令 | 权限与结果 |
|---|---|---|
| OPEN | CLAIM | 有效 proposal 经 CAS 后进入 CLAIMED |
| CLAIMED | START | 仅当前负责人或值班员，进入 IN_PROGRESS |
| CLAIMED / IN_PROGRESS | TRANSFER | 仅值班员，生成新负责人和新 revision |
| CLAIMED / IN_PROGRESS | COMPLETE | 仅当前负责人或值班员，进入 COMPLETED |
| OPEN / CLAIMED / IN_PROGRESS | CANCEL | 仅值班员，进入 CANCELLED |
| COMPLETED / CANCELLED | 任意旧命令 | 幂等返回终态或拒绝，不复活 |

### 8.7 时间与审计

- 原始来源时间永不被下游覆盖。
- 各层分别记录接收、审核、编译、入队、发送、确认、回执和对账时间。
- UI 同时显示绝对时间和相对时间，并在设备时间不可信时显示来源。
- 所有写操作记录 actor、区域、环境、命令 id 和幂等键。

### 8.8 Sidecar Control/Observation Contract v0

Sidecar 契约是 EventGrid 与传输模块之间唯一允许的边界。所有命令都包含：

```text
contract_version, command_id, idempotency_key, actor_id,
auth_projection_revision, requested_at, correlation_id
```

#### 控制命令

| 命令 | 必需语义 | durable 结果 |
|---|---|---|
| `SUBMIT_DELIVERY_INTENT` | intent id、canonical event id、revision、operation、目标区域/节点策略、codec/transport profile、优先级、业务 TTL 或墓碑 horizon | `ACCEPTED(job_id)`、`RETRYABLE_REJECT` 或 `PERMANENT_REJECT` |
| `SUPERSEDE_INTENT` | 被取代 intent id 与新 intent id | 仅终止未发送工作；已发送事实不删除 |
| `QUERY_TRANSPORT_STATE` | 事件、job、gateway 或 queue 过滤条件 | 当前投影与 observation watermark |
| `APPLY_TRANSPORT_PROFILE` | profile id、profile hash、期望旧 revision | CAS 成功或冲突；仅系统管理员 |
| `LAB_CONTROL` | 场景版本、seed、动作和虚拟时间 | Lab 状态 revision 与 trace watermark |

#### Observation 事件

| 事件 | 关键字段 |
|---|---|
| `INTENT_ACCEPTED/REJECTED` | intent id、job id、结果类别、持久时间 |
| `COMPILE_RESULT` | job id、wire profile、frame hash、encoded length、预算结果或字段级错误 |
| `ATTEMPT_OBSERVED` | attempt id、gateway、目标、开始/结束、结果范围和错误类别 |
| `TRANSPORT_ACK_OBSERVED` | packet id、scope、target、firmware/profile、观测时间 |
| `VERIFIED_INBOUND_FRAME` | frame id、sender/key binding、message type、object/revision、payload hash、接收时间 |
| `GATEWAY_STATE_CHANGED` | gateway revision、连接状态、firmware/profile、原因 |
| `CAPACITY_CHANGED` | queue/database 使用量、软/硬阈值和拒绝状态 |
| `DEAD_LETTERED` | 对象 id、失败类别、首次/最后时间、允许的恢复动作 |

#### 版本、鉴权与背压

- 未知 major contract version 直接拒绝；同 major 的新增可选字段允许旧消费者忽略，必需字段变化必须升级 major。
- mutation 命令校验实例凭证、actor、授权投影 revision、区域和动作；查询按最小权限裁剪。
- 相同 idempotency key + 相同规范化命令返回原 durable 结果；相同 key + 不同内容返回 `IDEMPOTENCY_CONFLICT`。
- 拒绝类别固定为 `INVALID`、`UNAUTHORIZED`、`UNSUPPORTED_PROFILE`、`IDEMPOTENCY_CONFLICT`、`CAPACITY`、`TEMPORARY_UNAVAILABLE`、`PERMANENT_COMPILE_FAILURE`。
- `CAPACITY/TEMPORARY_UNAVAILABLE` 是可重试拒绝；EventGrid 保留 Outbox。无效字段、越权、幂等冲突、未知 profile 和永久超预算是永久拒绝。
- Sidecar Ingress 先以独立事务写 InboxDedup/Job 或拒绝结果，再返回 durable result。EventGrid 以另一事务把 Outbox 标为 accepted、retryable 或 permanent failure；任何传输结果都不改写 Canonical revision。
- Observation 是追加事实，可按 watermark 重放；消费者确认丢失时从上次 watermark 幂等恢复。

## 9. 事件状态、修订和收敛

### 9.1 事件状态机

```mermaid
stateDiagram-v2
    [*] --> PENDING_REVIEW: 外部事件或现场上报
    [*] --> ACTIVE: 本地已授权 CREATE
    PENDING_REVIEW --> ACTIVE: 审核并发布 CREATE
    PENDING_REVIEW --> REJECTED: 审核拒绝
    ACTIVE --> ACTIVE: UPDATE（revision 增加）
    ACTIVE --> CLEARED: CLEAR
    ACTIVE --> CANCELLED: CANCEL
    CLEARED --> [*]
    CANCELLED --> [*]
    REJECTED --> [*]
```

“已更新”是 UI 的修订标签，不是终止业务状态；最新 `UPDATE` 后事件仍为 ACTIVE。`expired_now` 是根据当前时间计算的独立派生标志，不属于权威状态机：更高合法 `UPDATE` 可以延长有效期并清除该标志，后到的 `CLEAR/CANCEL` 必须覆盖本地过期显示。只有 `CLEAR/CANCEL` 是同一 event id 的权威墓碑。

### 9.2 operation 语义

| operation | 含义 | 允许的结果 |
|---|---|---|
| `CREATE` | 建立新事件链 | 产生 ACTIVE 事件 |
| `UPDATE` | 来源修订仍有效事件 | 更新 EventHead，保持 ACTIVE |
| `CANCEL` | 来源声明原事件事实被撤销、作废或误发；不表示曾经成立的情况已经解除 | 形成撤销墓碑 |
| `CLEAR` | 来源确认情况解除 | 形成解除墓碑 |

自然到期只把派生标志设为 `expired_now=true`，不得伪装成 `CLEAR`。

### 9.3 归并规则

| 输入 | 处理 |
|---|---|
| 同来源键、同 revision、同规范化哈希 | 幂等重复，记录但不重复应用 |
| 同来源键、同 revision、不同内容或 operation | 将该 revision 的所有变体标为冲突；EventHead 进入 CONFLICT 覆盖态并退到最高无冲突 revision |
| 更低 revision | 补历史或标记迟到，永不回滚 EventHead |
| 更高有效 revision | 按状态机推进 EventHead |
| `UPDATE/CLEAR/CANCEL` 先于 `CREATE` 到达 | 保存完整快照并推进最高有效事实，同时标记修订缺口 |
| 终态后更高 `CREATE/UPDATE` | 隔离；重新启用必须使用新 event_id |
| 终态后更高同类终态修订 | 可修正终态说明，不能复活 |

重启恢复和在线处理必须调用同一个归并器，禁止编写另一套恢复逻辑。

冲突结果必须与到达顺序无关。发现同 revision 第二个变体后，第一个变体也立即失去 Head 资格；该事件停止新增投递，已发送事实保留审计。冲突只能由来源发布更高 revision，或本地来源通过有审计的新 revision 解决；禁止静默挑选同 revision 的某个变体。冲突期间该事件不计入闭环成功。

### 9.4 墓碑

- `CANCEL/CLEAR` 必须形成墓碑。
- P0 在完整数据保留期内不自动删除墓碑。
- 后续压缩的最低保留期不得短于：最大事件寿命 + 最大离线/重试窗口 + 时钟容差 + 对账窗口。
- 没有双方同步水位证明时，不得提前压缩墓碑。

### 9.5 TTL 与时钟

- `expires_at` 是权威根值。
- Sidecar 对 `CREATE/UPDATE` 每次发送时重新计算业务剩余 TTL，并保守向下量化。
- `CREATE/UPDATE` 剩余 TTL 为零时停止发送。
- `CLEAR/CANCEL` 使用独立的墓碑传播 horizon，不受上一条业务 revision 的 `expires_at` 限制。
- 终端收到重复帧时，采用既有到期时间与新计算到期时间的较早者；重试不得延寿。
- 终端重启且无法证明时间可信时，将事件标为“状态待同步”，不得继续显示为 ACTIVE。
- 时钟跳变产生告警和审计，不生成 `CLEAR`。

## 10. 投递事实与 ACK 分层

投递不是一个标量状态，而是一组可独立出现的里程碑：

| 层级 | 事实来源 | 允许文案 | 绝不代表 |
|---|---|---|---|
| 已编译 | MeshCAP Compiler | “已编译 revision rN” | 已发送 |
| Sidecar 已入队 | 持久队列提交 | “已持久入队” | 网关已发 |
| 网关已发送 | Transport Attempt | “网关已发送” | 无线对端收到 |
| 无线 ACK 观测 | Transport Adapter | “观察到传输 ACK（范围：节点/路由/未知）” | 目标节点已收、人员已读、终端应用已接收、救援受理 |
| 终端应用确认 | MeshCAP `TERMINAL_CONFIRM` | “终端已接收 revision rN” | 人员已查看 |
| 人员回执 | Receipt | “成员提交 SEEN/SAFE/NEED” | 任务已完成或人员已获救 |
| 任务闭环 | Task revision | “任务已完成” | 来源事件已 CLEAR |

固定帮助文案：

- `传输 ACK：观察到无线传输层返回确认；确认范围见详情，不代表目标人员已读、已处理或已获救。`
- `已过期：事件自然失效，未收到来源解除。`
- `认领待确认：认领请求已发送，协调端尚未确认唯一负责人。`

北极星指标只使用逐节点 `TERMINAL_CONFIRM` 和引用最新有效修订的人员回执；任何 transport ACK 都不进入覆盖率。过期旧修订上的 ACK 或 Receipt 不计入有效覆盖。

## 11. MeshCAP wire-v0

### 11.1 目标

- 在当前目标 Meshtastic 配置下，每条核心消息单帧完成。
- 编码确定、可版本化、可生成黄金向量。
- 支持认证、防重放、修订、TTL、去重和有界文本。
- 同一业务输入在相同 profile 下产生相同字节结果。

### 11.2 P0 消息族

| 消息 | 用途 |
|---|---|
| `EVENT` | `CREATE/UPDATE/CANCEL/CLEAR` 事件修订 |
| `TERMINAL_CONFIRM` | 终端应用确认收到指定事件 revision |
| `RECEIPT` | `OBSERVE/CORRECT/RETRACT` proposal；OBSERVE/CORRECT 可携带 `SEEN/SAFE/NEED` |
| `TASK` | 任务创建、指派或状态命令 |
| `TASK_RESULT` | 认领 proposal、进度和完成结果 |
| `NODE_HELLO` | 节点启动或重连，触发协调端重放最新有效状态 |
| `ACTION_RESULT` | 协调端对 Receipt/Task proposal 的持久接受、拒绝或冲突结果 |

节点摘要、分片和多网关同步不进入 wire-v0。

### 11.3 公共逻辑头

公共头表达以下语义，不在本设计阶段臆测字段宽度：

- wire 版本与消息类型。
- 网络域、区域域和 codec profile。
- 稳定对象短标识与 revision。
- sender、sender epoch 和 sequence。
- 剩余 TTL。
- key id 与认证标签。

类型载荷包含 operation、类别、严重度、区域码和有界业务码/短文本。

### 11.4 确定性压缩

- 身份、operation、revision、TTL、区域、严重度和认证字段不可裁剪。
- 类别、区域、需求和任务状态使用版本化码表。
- 展示文本按固定 UTF-8 安全规则缩短，并设置 `TEXT_TRUNCATED` 标志。
- 完整原文保留在 EventGrid，终端明确显示文本已压缩。
- 禁止 LLM 摘写。
- 超预算在入队前失败并给出字段级诊断；禁止静默分片或静默丢字段。

### 11.5 帧预算冻结门槛

实现前必须用 Lab 和两台目标真机产生 Payload Budget Report，冻结：

- 目标固件、频段和 Meshtastic channel/profile。
- 可用应用载荷上限。
- 传输头、MeshCAP 头和认证开销。
- 每类消息最坏编码长度。
- 安全余量。
- 码表和字段宽度。

所有黄金向量必须小于冻结预算；核心帧超预算数量必须为零。若超预算，优先缩减码表或文本，不启用分片。

### 11.6 认证与防重放

- MeshCAP 对逻辑头和载荷做应用层认证，不能只依赖 Meshtastic channel 配置。
- `sender_epoch + sequence` 构成防重放键，接收端持久化滑动窗口。
- key id 必须绑定 sender/device、区域和允许的消息动作；协调端签发事件/任务命令的密钥与终端上行密钥分离。
- 认证失败、旧 epoch、重复 sequence 和过期帧均不得改变业务状态。
- 算法、key/tag 长度和轮换窗口在实现前通过威胁模型和帧预算联合冻结。
- 只允许标准密码方案，禁止自研算法。

### 11.7 Terminal Agent 行为

- 事件帧只有在版本、认证、重放、TTL 和码表检查全部通过后才进入本地收件箱。
- `TERMINAL_CONFIRM` 只证明 Terminal Agent 已持久接受指定 revision。
- Receipt 和 Task 操作使用稳定 proposal id、base revision 和本地 actor/device 绑定。
- proposal 在收到 `ACTION_RESULT` 前按有界策略重试，重复发送保持幂等。
- 本地 UI 必须区分“已在本机记录”“已发出”“协调端已接受”“被拒绝/冲突”。
- P0 的 `NEED` 无线载荷只允许结构化需求码，不发送人员自由文本。
- 节点存储丢失或时钟不可信时，先进入“状态待同步”，通过 `NODE_HELLO` 请求最新有效事件和墓碑。

## 12. AstrMesh Sidecar

### 12.1 Ingress 与 Outbox

- EventGrid 事务原子写入 `CanonicalEventRevision + DeliveryIntent/Outbox`。
- Sidecar 幂等消费 Outbox，并在独立事务中原子写入 `OutboxInboxDedup + DeliveryJob`。
- EventGrid 事务成功后，即使 Sidecar 暂时不可用，业务事实和投递意图也不会丢失。
- 消费响应丢失时，Sidecar 用 intent id 返回已有 DeliveryJob，不重复创建。
- Connector Inbox 只有在持久化成功后才返回“已接收”。
- “已接收”不表示已审核、已编译、已入队无线链路或已送达。
- 所有命令带幂等键，重试不会重复创建事件、回执或任务。

### 12.2 持久队列与重试

- 传输采用至少一次投递。
- 每次尝试新增 Attempt；不覆盖上次结果。
- 重启后，租约超时的 Attempt 可以重试。
- 重试受 TTL、最大重试策略和队列上限约束。
- 已被更高修订取代且尚未发送的旧 Job 可以终止。
- `CANCEL/CLEAR` 和最新有效修订优先于旧 `CREATE/UPDATE`。
- 重试永远不能延长事件有效期。

### 12.3 硬件生命周期

- P0 只支持一个串口网关。
- 端口打开、断连、重连、固件信息和错误分类进入传输时间线。
- 串口断连不会丢失队列。
- 设备重连后先完成身份与 profile 检查，再恢复发送。
- Sidecar 停止时完成队列状态落盘和设备句柄清理。

### 12.4 入站处理

顺序固定为：

```text
接收原始帧
→ 长度与版本检查
→ 认证与防重放
→ TTL 检查
→ 帧级去重
→ 类型解码
→ Sidecar 事务写 VerifiedInboundFrame + InboxDedup
→ EventGrid 幂等消费 VerifiedInboundFrame
→ EventGrid 事务写 Receipt/Task proposal/领域审计
→ 统一时间线投影更新
```

任何校验失败都进入分类计数和审计，但不得改变业务状态。Sidecar 不执行 Receipt、Task 或 EventHead 归并；它只产出经过传输校验的入站事实。

### 12.5 对账

恢复后按以下键对账：来源键、最高 revision、operation、规范化哈希。

- 补投最新有效状态或墓碑。
- 旧 Job 标记 superseded，不删除审计记录。
- Receipt 和 Task 事实独立回传。
- 同修订异内容进入隔离队列。
- 对账结果固定分为：已应用、重复、拒绝、冲突。
- 仅冻结发生冲突的事件编辑，不阻断其他现场回执。

### 12.6 可用性分层

| 故障层 | 允许继续 | 必须阻断或降级 |
|---|---|---|
| Transport/Sidecar 设备适配不可用，但 EventGrid 账本可写 | 创建和审核业务事实、写 Outbox、查看历史 | 显示“等待传输”；不得声称已入 Sidecar 队列 |
| EventGrid 领域账本不可写 | 查看缓存状态；Terminal Agent 可保留本地未提交 proposal | 所有权威业务写入阻断；不返回应用级持久接受 |
| AstrBot 插件不可用 | Runtime、Sidecar、Terminal Agent 和缓存授权范围内的入站处理继续；通知积压 | AstrBot WebUI 与新身份映射变更不可用 |
| 授权投影超过冻结离线窗口 | 读取和本地 proposal 暂存 | 发布、任务调度和权威状态改变 fail closed；入站动作标为授权待确认 |

Runtime 持有带 revision、有效期和签名的授权投影。G0 冻结最大离线窗口，使常规断网期间无需在线查询 AstrBot；授权撤销的离线传播限制必须在设置和审计中明确。

### 12.7 逐层失败契约

| 失败 | durable-ack 点与系统处理 | 用户可见状态 | 恢复 |
|---|---|---|---|
| EventGrid 数据库满或事务失败 | 不提交 Canonical/Outbox，不返回持久成功 | “业务存储不可写” | 释放容量后由原命令幂等重试 |
| 编译永久超预算或未知 profile | Sidecar 不创建可发送 Attempt，持久返回 `PERMANENT_REJECT`；EventGrid 用独立事务把 Outbox 标为 permanent failure | 显示字段级预算诊断 | 值班员创建新 revision 或修复 profile；禁止修改已审计 revision |
| Outbox 已被 Sidecar 消费但响应丢失 | Sidecar 已提交 InboxDedup+DeliveryJob；重复 intent 返回原 job | 可短暂显示“同步传输队列中” | 自动幂等重试 |
| Sidecar 队列达到硬上限 | 不丢弃 Outbox；Sidecar 返回容量拒绝 | “传输队列已满，业务事实已保存” | 容量恢复后重试；持续超限进入管理员告警 |
| 发送结果未知 | Attempt 标记 UNKNOWN，不推导 ACK | “发送结果未知” | 在 TTL 与速率预算内重试相同幂等帧 |
| 入站帧已持久，但 EventGrid 提交失败 | VerifiedInboundFrame 保持未消费；不发送 ACTION_RESULT success | Terminal Agent 显示“协调端未确认” | EventGrid 恢复后重放 Inbox |
| Receipt/Task proposal 已提交，但 ACTION_RESULT 丢失 | EventGrid 已保存结果；重复 proposal 返回相同结果 | “结果确认中” | Terminal Agent 有界重试 |
| 不可恢复认证、版本或冲突错误 | 不改变业务状态，进入聚合拒绝日志；必要时死信 | 明确错误类别 | 人工修复 key/profile/来源 revision 后产生新输入 |

任何 HTTP 2xx、wire 确认或 UI 成功都只对应表中明确的持久提交边界。死信必须保留原始标识、失败类别、首次/最后失败时间和恢复动作，不能包含密钥或敏感正文。

## 13. AstrMesh Lab

### 13.1 产品职责

Lab 不是演示动画。它是确定性验证环境，必须复用生产 MeshCAP、归并器、持久队列和 Transport Port。

### 13.2 场景模型

每个场景保存：

- 场景版本与固定 seed。
- 虚拟时钟起点。
- 6 个节点的角色、区域和持久状态。
- 事件与任务输入。
- 故障时间表。
- 预期 trace 摘要和最终 EventHead。

相同版本和 seed 重复运行必须得到相同 trace 和最终态。

### 13.3 P0 故障矩阵

| 类别 | 场景 |
|---|---|
| 传输 | 丢包、重复、乱序、延迟、单向断网、双向断网、串口断连 |
| 重启 | Canonical 提交前后、Outbox 提交后、发送前后、ACK 前后、Sidecar 重启、节点重启 |
| 修订 | 旧修订晚到、终态先到、修订缺口、同 revision 异内容 |
| 时间 | TTL 边界、时钟跳变、重试跨过期 |
| 安全 | 坏认证标签、旧 epoch、sequence 重放、未知 key id |
| 任务 | 两人并发认领、认领后离线、完成结果重复 |
| 容量 | 队列满、磁盘满、WAL/checkpoint 压力、六节点同时上行碰撞、合法节点超速 |

### 13.4 Lab 不变量

1. EventHead 收敛到最高有效修订。
2. 墓碑后旧帧永不复活。
3. 已持久接收的事实重启后不丢。
4. 重复投递不重复生成 Receipt 或 Task revision。
5. 重试不延长 TTL，过期不等于解除。
6. 认证失败和重放产生零业务状态变更。
7. 无线 ACK 零次计为人员已读或任务完成。
8. 并发认领最多一个确认负责人。
9. 所有当前态可由事实日志重建。
10. 同一场景可以在两台真机上复跑；真机结果只证明互操作，不外推覆盖率。
11. 同一修订事实集合以不同到达顺序重放，得到相同 CONFLICT/EventHead 结果。
12. 陈旧、越权和非当前负责人 Task proposal 均不改变 TaskHead。

## 14. EventGrid 信息架构与交互

### 14.1 整体设计方向

EventGrid 是安静、务实、可扫描的工作台，不是营销首页或科幻态势大屏。

- 桌面端以表格、分栏详情、时间线和状态带为主。
- 现场移动端保留回执、认领、进度和需求上报核心动作。
- 避免卡片墙、嵌套卡片、装饰性指标和无意义大标题。
- 圆角不超过 8px；状态不只依赖颜色。
- 操作按钮使用明确图标和文字；陌生图标提供 tooltip。

### 14.2 五个页面

#### 总览

- 顶部常驻链路范围状态：互联网、AstrBot、Sidecar、网关、Mesh、最后同步时间。
- 当前事件表。
- 区域回执矩阵。
- 未解决需求和任务队列。
- 队列积压、最老待发时间和数据截至时间。

总览不把无线 ACK 汇总成“人员已读率”。

#### 事件台

- 左侧事件表，右侧详情。
- 首屏固定显示来源、来源组织、DRILL、修订、有效期、业务状态和目标区域。
- 业务时间线与投递时间线并列但不合并。
- 支持审核、编译预览、发布、更新、`CLEAR/CANCEL`。
- 显示压缩差异、截断标志和帧预算结果。

#### 现场

- 区域和节点矩阵。
- 人员回执与 NEED 队列。
- 任务表及行内认领、转派、开始和完成。
- 默认只显示当前区域和待处理项。
- P0 不显示精确地图。

#### Lab

- 场景选择、固定 seed 和运行环境。
- 断网切换、丢包与延迟控制、乱序、节点/Sidecar 重启。
- 6 节点状态、事件日志、时间轴、暂停、单步和回放。
- Lab 使用独立数据和明显环境标识。

#### 设置

- Sidecar 与串口网关。
- 区域、类别和需求码表。
- 角色与 AstrBot 身份映射。
- 数据保留和审计导出。
- P1 才显示 DBJD 来源白名单、地区、灾种、HMAC 和连通性检查。

### 14.3 来源、可信度和演练的永久分层

“来源可信度”和“是否演练”是两个独立轴：

- 已验证来源：盾牌图标 + 来源组织 + source id。
- 本地管理员事件：组织图标 + 创建者。
- 现场上报：警示图标 + 虚线边界 + 固定文案“现场上报·未经核实”。
- DRILL：全页顶部状态带、水印和独立频道。

DBJD 演练必须同时显示“已验证来源”和“DRILL”，两个标识不能互相覆盖。红色只表达严重度，绿色只表达安全或完成；每个状态都有图标和文字。

### 14.4 断网、冲突与恢复

- 断网状态条说明具体断开的层级，不能只写“离线”。
- 本地可执行操作写入持久队列，显示作者、设备时间和“待同步”。
- 仅传输适配不可达时仍允许业务写入和 Outbox 提交；只有 EventGrid 领域账本不可写或授权失效时才阻断权威写操作。
- 同 revision 异内容冲突显示阻断告警，禁止自动择一。
- 认领冲突显示唯一确认负责人，并保留其他 proposal。
- 对账页面展示已应用、重复、拒绝、冲突数量及逐条原因。
- 禁止无限 loading；每个等待态必须有最近一次进展和重试动作。

### 14.5 可访问性与响应式

- 状态不只依赖颜色，图标和文字必须同时存在。
- 键盘可完成事件审核、任务筛选和主要表格操作。
- 所有表单错误在字段附近显示，并在提交摘要中列出。
- 焦点样式、对比度和点击目标满足常规可访问性要求。
- 移动端不压缩成不可读表格；现场页使用分组列表和固定底部主操作。
- 尊重 `prefers-reduced-motion`，Lab 动画可暂停。

### 14.6 Terminal Agent 操作面

黄金旅程中的现场离线动作使用 Terminal Agent，不使用 EventGrid 移动端假装远端节点。EventGrid 移动端只服务能够访问 Runtime 的值班员或现场协调者。

Terminal Agent 是一个本地主机离线应用，固定包含五个紧凑视图：

| 视图 | 内容与主操作 |
|---|---|
| 状态栏 | 当前设备、预配置 actor、区域、无线/协调端状态、授权有效期、最后同步时间 |
| 事件收件箱 | 最新有效事件、revision、来源类别、DRILL、`expired_now`、未读仅表示本地 UI 未查看 |
| 事件详情/回执 | 压缩文本提示、有效期、所见 revision；提交 `SEEN/SAFE/NEED` 结构化 proposal |
| 任务 | OPEN/CLAIMED/IN_PROGRESS、负责人和 base revision；认领、开始、完成 proposal |
| 发件与同步 | 本机已记录、待发送、已发出、协调端已接受、拒绝、冲突、状态待同步 |

交互规则：

- 回执和认领从事件详情进入，最多两次主要操作；危险或不可逆动作需要明确确认。
- proposal 发送后不跳成成功，直到收到 `ACTION_RESULT=ACCEPTED`。
- `RETRYABLE_REJECT` 保留 proposal 并显示下一次尝试；`PERMANENT_REJECT` 显示原因和可执行恢复动作。
- 旧 base revision、非当前负责人和授权过期分别显示“任务已更新”“你不是当前负责人”“授权待同步”，不合并成通用失败。
- 节点存储丢失、未知 profile 或时钟不可信时，首页进入“状态待同步”，仍可查看审计记录，但禁止权威任务操作。
- P0 actor 在管理员预配置时绑定设备；UI 始终显示当前 actor/device，明确说明这证明设备身份而非强验证操作者本人。
- 不依赖颜色表达 DRILL、过期、冲突或确认状态；支持键盘、清晰焦点、屏幕阅读标签和 reduced motion。
- 目标视口包括现场小型笔记本和普通手机宽度的本地浏览器，但 BLE 与原生移动客户端不进入 P0。

## 15. AstrBot 插件设计

### 15.1 责任

- AstrBot 群和用户身份映射。
- 区域与动作权限判定。
- EventGrid WebUI 入口与 loopback API 代理。
- 新事件、重要修订、`NEED`、任务指派、`CLEAR/CANCEL`、网关异常通知。
- 会话与区域默认值映射。
- Sidecar、Connector 和 DBJD 软依赖状态展示。

### 15.2 约束

- 实现基线按 AstrBot v4.26.5 设计；使用插件 Web API 时最低版本不得低于 4.26。
- 插件不保存业务主库和传输主队列。
- 插件不持有串口句柄，不 import DBJD 内部模块，不读 DBJD 或 Sidecar 数据库。
- 后台通知任务必须可取消，重载后幂等恢复。
- 配置和密钥由 AstrBot 配置注入；敏感值不进入日志。
- `get_registered_star()` 仅用于软依赖探测和状态展示。

### 15.3 通知策略

| 事件 | 默认通知 |
|---|---|
| 新事件或重要 UPDATE | 目标区域值班群，带来源、revision 和有效期 |
| `NEED` | 值班员与目标区域协调群 |
| 任务被确认认领/转派 | 负责人和任务调度者 |
| `CLEAR/CANCEL` | 原事件目标群 |
| 网关离线、积压超阈值、对账冲突 | 系统管理员和值班员 |
| 无线 ACK | 不作为人员通知；只在投递时间线显示 |

相同事件的快速连续修订可以合并通知，但审计时间线保留每个 revision。

## 16. Connector 与 DBJD P1

Connector 是来源适配包，不是第四套产品：它不拥有独立业务状态、用户界面或无线发送路径。

### 16.1 已知基线

按用户提供的 2026-07-15 基线，DBJD 为 `v1.6.0-beta.1`、主分支提交 `9c77c1d`；已有统一 EventEnvelope 和 EventPipeline，但没有稳定第三方事件接口。现有 `/ws` 与 `/api/events` 不能作为正式联动契约。该事实未在当前空工作区内独立复核，因此在 P1 开始前必须重新核验上游版本和公开接口。

### 16.2 正式流向

```mermaid
sequenceDiagram
    participant S as DBJD NormalizedEventSink v1
    participant I as AstrMesh Connector Inbox
    participant E as EventGrid
    participant C as MeshCAP Compiler
    participant Q as Sidecar Queue
    S->>I: 异步 HMAC webhook
    I-->>S: 仅确认已持久接收
    I->>E: 待审核事件
    E->>E: 白名单、事实保真、人工确认
    E->>C: 已批准 canonical revision
    C->>Q: 单帧 DeliveryJob
    Note over S,Q: DBJD 永不等待审核、无线发送或人员回执
```

### 16.3 P1 准入条件

- 上游契约已合并到明确发布版本，而非仅存在 PR 或类名。
- 公开 schema、版本策略、四种 operation 样例和错误语义齐全。
- AstrMesh 契约测试可在不 import DBJD 的情况下运行。
- webhook 包含 key id、时间戳、nonce、body hash 和签名。
- 签名使用公开冻结的 canonical byte serialization，避免字段顺序或编码差异产生不同签名。
- 每次来源投递具有稳定 `delivery_id`；nonce 用于单次请求防重放，delivery id 用于合法业务重试幂等。
- 相同 nonce + 相同 body 返回原持久结果；相同 nonce + 不同 body 拒绝并告警。
- 相同 delivery id + 相同规范化 body 在新 nonce 下返回原持久结果；相同 delivery id + 不同 body 进入冲突。
- nonce 持久化去重，具备重放窗口和密钥轮换方案。
- 只允许一个白名单来源、地区和灾种。
- 白名单来源必须通过 operation 语义一致性测试；来源不提供 CLEAR 时，AstrMesh 只能显示来源过期或未解除，禁止推断 CLEAR。
- 真实事件每个 revision 都需要显式人工确认。
- 自动下发只允许隔离的 DRILL 频道。
- 联动失败进入旁路告警和死信，不阻塞 DBJD。

### 16.4 明确禁止

- 正式版本拼接 `/ws` 与 `/api/events`。
- import DBJD 内部 Python 模块。
- 读取 DBJD 数据库。
- 由 AstrBot `get_registered_star()` 获取业务数据。
- Connector 直接构造无线帧或绕过审核。
- 对缺失字段做 LLM 推断。

## 17. 安全、隐私与安全表达

### 17.1 威胁面

- 伪造来源事件。
- webhook 与 MeshCAP 重放。
- 旧 revision 复活。
- Sidecar 本机接口被未授权访问。
- AstrBot 群身份误映射或越权。
- 密钥、原文或人员回执进入日志。
- Lab 数据误入生产环境。

### 17.2 控制

- Sidecar 默认只监听 loopback 或操作系统本地安全通道。
- 插件到 Runtime 使用每安装实例凭证和最小权限。
- loopback Web API 校验 Origin/CSRF、实例凭证和请求速率；“仅监听本机”不能替代授权。
- Connector HMAC 与 MeshCAP 应用层认证分别管理密钥域。
- 终端 key id 绑定设备、区域、actor 投影和允许动作；不存在所有节点共用的万能写密钥。
- 协调端命令密钥与终端上行密钥分离，支持撤销、轮换和 epoch 更新。
- 防重放状态持久化；重启不能清空窗口后接受旧帧。
- 权限默认拒绝，区域和动作同时校验。
- Lab 与生产使用不同数据库、密钥和醒目标识。
- 日志不记录密钥、完整签名、私密原文或可直接识别的人员回执内容。
- 安全 profile 在实现前通过威胁模型与帧预算联合冻结。
- MeshCAP wire-v0 只承诺应用层认证，不单独承诺机密性；生产 profile 必须验证 Meshtastic channel 加密已启用。P0 wire 禁止人员自由文本，敏感内容不得进入无线载荷。

### 17.3 隐私与数据最小化

- MeshCAP 只发送完成现场动作所需的最少字段。
- AstrBot 插件保存身份映射；核心账本优先保存稳定 actor id，而非平台展示名。
- 导出默认脱敏节点和人员标识。
- 数据清理可以删除正文和展示信息，但不得提前删除防复活所需墓碑。

## 18. 持久化、保留与可观测性

### 18.1 持久化

- 本地事务数据库开启适合崩溃恢复的日志模式。
- 修订、DeliveryAttempt、Receipt、Task revision 和审计日志是事实记录。
- EventHead、队列汇总和仪表指标是可重建视图。
- 数据库迁移必须可备份、失败回滚并记录版本。

### 18.2 保留策略

保留策略按数据类别配置：

- 事件正文和展示文本。
- 人员回执与任务详情。
- 传输 Attempt 和诊断数据。
- 墓碑、最小身份和审计元数据。

P0 默认不自动删除墓碑。实现前根据最大事件寿命、离线窗口、时钟容差和对账窗口计算最低安全保留期，并固化到部署 profile。

### 18.3 可观测性

至少提供：

- 网关连接状态、固件/profile 和最后活动时间。
- 队列深度、最老待发时间、重试和死信数量。
- 每个事件最新 revision、目标节点、终端确认和有效回执。
- 重复、迟到、冲突、过期、认证失败和重放拒绝计数。
- AstrBot 最后同步和通知积压。
- Lab 场景版本、seed、trace hash 和最终状态摘要。

所有层使用同一个 correlation id / canonical event id 串联时间线。

### 18.4 Airtime、存储与 CPU 预算

G0 除单帧大小外，还必须冻结 Airtime/Storage/CPU Budget Report：

- 每类帧在目标 radio profile 下的 airtime 和最坏重试成本。
- 六节点同时确认、回执和任务 proposal 的碰撞场景。
- 每节点上行速率、随机退避和协调端下行速率上限。
- Outbox、Sidecar Queue、VerifiedInbound Inbox 和数据库的软/硬容量。
- WAL/checkpoint、磁盘预警、审计聚合和拒绝日志压缩策略。
- 合法持钥节点超速时的限流与隔离，不允许其挤满业务账本。
- 保留期内 DeliveryAttempt、墓碑、防重放窗口和 trace 的最坏磁盘占用。

达到硬上限时 fail closed 并保留已提交事实，禁止无提示丢弃最旧记录。

### 18.5 回滚与补偿

- 代码回滚：只允许回到仍能读取当前数据库 schema、wire profile 和 key epoch 的版本；否则启动阻断。
- 配置回滚：每次变更版本化并审计，回滚产生新配置 revision，不覆盖历史。
- 数据库回滚：迁移前验证备份可恢复；迁移采用前向兼容窗口和明确降级阻断条件。
- Wire profile：已发布的 wire-v0 黄金向量在 P0 生命周期内保持可解码；新 profile 不改写旧字节语义。
- 业务事实：已经传播到无线链路的事实不能靠恢复旧数据库撤销，只能发布补偿事实。
- 误发 `CLEAR/CANCEL`：同一 event id 不复活；使用带 lineage 的新 event id 重新发布，并在 UI 关联原事件。

## 19. 成功指标

### 19.1 北极星指标

有效事件闭环覆盖率按生产与 DRILL 分开计算，绝不混为一个数字。每次计算绑定一个不可变 `measurement_profile_id`，其中冻结评估窗口、迟到宽限、目标终端确认策略和区域成员集合。

#### 评估集合

- 评估窗口使用 UTC 半开区间 `[window_start, window_end)`。
- 计算截止点为 `window_end + late_arrival_grace`；宽限值由 G0 runtime profile 冻结，不能事后为改善数字而调整。
- 事件链在以下任一条件发生于评估窗口时进入分母：收到来源 CLEAR，或最新 ACTIVE revision 到达 `expires_at` 但没有 CLEAR。
- 事件链必须至少有一个已审核并发布的 CREATE；审核前 REJECT 不进入分母。
- 已发布后发生 CANCEL 的事件不作为成功闭环样本，单独进入“发布后撤销率”和事实转换护栏；不得与 CLEAR 合并计成功。
- 未解决同 revision 冲突不排除样本，而是使该样本失败，避免通过丢弃困难样本美化指标。
- 仍 ACTIVE 且未到 expires_at、也未收到 CLEAR 的事件尚未进入分母。

#### 成功条件

一个分母事件只有同时满足以下条件才进入分子：

1. `measurement_profile_id` 在事件首次发布时快照目标区域、目标节点集合和 `minimum_terminal_confirmations`，此后不能追溯修改。
2. CLEAR 前最后一个无冲突 ACTIVE revision 在截止点前达到最低逐节点 `TERMINAL_CONFIRM` 策略。
3. 至少一个符合第 8.5 节全部条件的有效 Receipt 引用该 ACTIVE revision。
4. 来源 CLEAR revision 在截止点前达到同一目标策略；`transport_ack_observed` 不参与判断。
5. 事件在截止点没有未解决 revision 冲突、认证冲突或对账死信。

因此：

```text
截止点前满足五项成功条件的分母事件链数量
------------------------------------------
评估窗口内进入分母的全部事件链数量
```

分母为 0 时显示 `N/A`，不能显示 100%。截止点后的迟到事实保留审计，但不回写已经发布的周期快照；需要重算时生成带新 profile/revision 的修正版指标。`expired_now=true` 且没有来源 CLEAR 的事件进入分母但不能进入分子。

### 19.2 发布护栏

- 事实转换错误：0。
- 旧修订重新生效：0。
- ACK 语义误报：0。
- 核心帧超预算：0。
- 坏认证或重放导致业务状态变化：0。
- 真实事件自动下发：0。
- 零硬件演示从干净状态完成时间：不超过 10 分钟。

### 19.3 运营指标

- 最新 revision 收敛时间分布。
- 队列最老年龄和死信率。
- 同 revision 冲突数。
- 有效 Receipt 比例和所见 revision 分布。
- 任务认领确认时间和冲突率。
- Lab 场景重复运行一致率。
- 真机与 Lab 黄金向量一致率。

## 20. 验证与验收计划

### 20.1 契约与状态测试

- 四种 operation 的完整快照样例。
- 同 revision 同 hash 幂等。
- 同 revision 异内容隔离。
- 同一冲突事实集合按不同排列输入，EventHead 结果一致。
- `CLEAR r3` 先到、重启后 `CREATE r1` 到达。
- 终态后更高 `UPDATE` 不复活。
- TTL 边界和重试不延寿。
- 任务完成不自动 CLEAR。
- Task proposal 的重复 id、陈旧 base revision、转派后旧负责人完成和确认超时。
- Receipt 必须引用所见 revision。

### 20.2 Wire 测试

- 每个消息族的黄金编码向量。
- 最短、最长和非法字段组合。
- UTF-8 安全截断与 `TEXT_TRUNCATED`。
- 未知版本、未知 key、坏认证、重放和过期。
- 稳定短 id 碰撞/耗尽、revision 溢出和未知码表/profile 均 fail closed。
- 最坏编码长度小于冻结帧预算。

### 20.3 崩溃恢复

- 事务提交前后强制退出。
- 入队后、发送前、发送后、ACK 前后重启。
- Sidecar 重启、AstrBot 插件重载、节点重启。
- 队列满、磁盘满和入站已持久但领域提交失败。
- 从事实日志删除物化视图后重建相同 EventHead。

### 20.4 端到端

- 六节点十分钟零硬件演示。
- 丢包、重复、乱序、断网和恢复。
- 人员回执、认领冲突、任务完成和来源 CLEAR。
- 两台真实节点复跑完全相同的输入向量和场景顺序。

### 20.5 UX 与语义检查

- 无线 ACK 的所有页面和通知都不出现“已读”。
- 自然过期不出现“已解除”。
- 来源可信度和 DRILL 同时可见且不只依赖颜色。
- 断网时所有写操作有明确持久/失败状态。
- 回执和认领在移动端不超过两次主要操作。
- 总览、事件台、现场、Lab、设置在桌面和移动视口无内容重叠或截断。

## 21. 交付里程碑

### G0：规格与风险冻结

在写协议实现前交付：

- Payload Budget Report。
- Airtime/Storage/CPU Budget Report。
- wire-v0 字段表和黄金向量。
- 威胁模型与安全 profile。
- 区域、类别、需求和任务码表 v0。
- 事件寿命、离线窗口、对账窗口和墓碑最低保留期。
- 目标真机、固件、频段和 Meshtastic profile 矩阵。
- 目标固件下 transport ACK 的 scope、target 和失败语义实测报告。
- Terminal Agent spike：两台宿主连接设备完成 EVENT、TERMINAL_CONFIRM、Receipt proposal、ACTION_RESULT 的最小往返。
- P0 目标区域最低终端确认策略和授权投影离线有效窗口。

所有 G0 产物放入 `artifacts/g0/<profile-id>/`，由 `g0-manifest.json` 记录 schema version、责任角色、生成时间、输入版本、SHA-256、状态和批准者。通过阈值如下：

| 产物 | 责任角色 | 格式 | 通过阈值 |
|---|---|---|---|
| Payload Budget | MeshCAP 负责人 | `payload-budget.json` + Markdown 报告 + golden vectors | 所有 P0 核心帧最坏长度不超过可用载荷 90%；身份/revision/认证无裁剪；超预算 0 |
| Airtime/Storage/CPU Budget | Sidecar/Lab 负责人 | 原始 trace + `resource-budget.json` + 报告 | 符合所选地区 duty-cycle；六节点碰撞场景最终收敛；最小主机 24 小时压力场景无事实丢失，CPU p95 < 70%，计划磁盘占用 < 80%，硬上限静默丢弃 0 |
| wire-v0 字段与黄金向量 | MeshCAP 负责人 | versioned schema + binary vectors + hash 清单 | 所有消息族 encode/decode round-trip；未知版本/profile fail closed；跨 Lab/真机字节一致 |
| 威胁模型与安全 profile | 安全评审者 | threat model + `security-profile-v0.yaml` | 未解决 Critical/High 风险 0；key/action 绑定、重放、撤销、CSRF/Origin 和限流测试通过 |
| 码表 v0 | EventGrid 领域负责人 | versioned JSON schema/data | P0 区域、类别、需求和任务值 100% 可编码；未知值确定拒绝；无碰撞 |
| Runtime profile | 可靠性负责人 | `runtime-profile-v0.yaml` | 明确 retry/backoff、队列上限、TTL 量化、离线/对账窗口、保留期、WAL/checkpoint、告警阈值；墓碑期满足第 9.4 节公式 |
| 真机/固件/profile 矩阵 | 硬件集成人 | inventory + test report | 设备 A 网关与设备 B Terminal Agent 各完成冷启动、断连、重连和最小往返；不支持组合明确拒绝 |
| ACK 语义报告 | 硬件集成人 | packet trace + firmware/profile mapping | 每种观测都有 scope/target 或 unknown；任何 ACK 都不进入覆盖率 |
| Terminal Agent spike | Terminal 负责人 | trace、截图、持久化重启报告 | EVENT → TERMINAL_CONFIRM → Receipt proposal → ACTION_RESULT 完整往返；重启后 proposal 不重复、不丢失 |
| Metric/Auth/UX profile | 产品、权限与 UX 负责人 | `product-profile-v0.yaml` + screenshot checklist | 冻结 measurement profile、目标确认策略、授权离线窗口、通知合并/积压阈值；EventGrid 与 Terminal 核心流满足 WCAG 2.2 AA，回执和认领不超过两次主要操作 |

`g0-manifest.json` 只有在所有条目为 PASS、哈希可复核且无 Critical/High 遗留时才为 PASS。任何数值修改都生成新的 profile id 和完整重验，禁止只改文档中的一个数字。

G0 未完成前不做日历承诺，也不把五页 UI、六节点规模或真机闭环宣称为已证明可完成。

### P0.1：最薄真实纵切

- `RESOURCE_LOW CREATE r1`。
- Canonical 修订日志、EventHead、Outbox 和持久 Sidecar 队列。
- 一个 Lab 节点的 EVENT、终端确认和 Receipt。
- 一个参考 Terminal Agent 的本地收件箱和 proposal 状态。
- EventGrid 事件台、现场和 Lab 三个最小工作面。

### P0.2：闭环与故障恢复

- 六节点、结构化回执、任务认领与完成。
- UPDATE/CANCEL/CLEAR、TTL、墓碑和冲突隔离。
- 丢包、重复、乱序、断网、重启和回放。
- 总览、现场和 Lab 页面。
- 补齐总览与最小设置，使五页信息架构在 P0 内完成；完整 Connector 设置仍属于 P1。

### P0.3：AstrBot 与真机候选版

- AstrBot 身份、权限、通知、会话和 WebUI。
- 设备 A 作为单串口 Sidecar 网关，设备 B 作为单串口 Terminal Agent 现场节点。
- 两台真实设备按固定 A/B 拓扑复跑。
- 十分钟演示和完整验收报告。

### P1：DBJD Connector Beta

只有第 23 节 Entry Gate 全部通过后启动运行时接入。

## 22. P0 Definition of Done

P0 只有在以下条件全部有证据时才完成：

### 22.1 证据协议

每个候选版创建 `artifacts/verification/<candidate-id>/verification-manifest.json`。每条证据必须包含：

```text
test_id, candidate_id, build_commit_or_source_hash, result,
started_at, finished_at, environment, runtime_profile_id,
wire_profile_id, hardware_inventory, lab_seed, correlation_id,
trace_sha256, evidence_files, verifier
```

最低证据矩阵：

| Test ID | 覆盖 | 必需证据 |
|---|---|---|
| `G0-PROFILE-001` | 第 21 节全部 G0 产物 | PASS manifest、全部产物 hash、无 Critical/High 遗留 |
| `CONTRACT-001` | NormalizedEvent、Sidecar v0、ACTION_RESULT | 正常、边界、永久拒绝、可重试拒绝和幂等冲突结果 |
| `MERGE-001` | revision、墓碑、冲突、Receipt、Task | 排列测试 trace 与相同最终 Head hash |
| `WIRE-001` | 全消息族、帧预算、未知 profile | golden vectors、真机/Lab 字节 diff=0、超预算=0 |
| `RECOVERY-001` | 双账本、Outbox/Inbox、重启、满盘/满队列 | 故障点 trace、重建前后 Head hash、静默丢事实=0 |
| `SECURITY-001` | 身份绑定、越权、重放、CSRF/Origin、限流 | 攻击用例结果；未授权业务状态变化=0 |
| `LAB-E2E-001` | 六节点十分钟黄金旅程 | 固定 seed、全链路 trace、完成时间、对账摘要 |
| `ASTRBOT-E2E-001` | 群身份、区域权限、通知、插件重载 | 权限矩阵、通知样本、重载前后 correlation timeline |
| `TERMINAL-E2E-001` | 收件箱、Receipt/Task proposal、ACTION_RESULT、重启 | Terminal 状态截图、proposal 去重和持久化 trace |
| `HARDWARE-E2E-001` | 设备 A 网关 + 设备 B Terminal Agent | inventory、firmware/profile、串口 trace、端到端结果 |
| `UX-SEMANTICS-001` | EventGrid 五页和 Terminal UI | 桌面/移动截图、WCAG 检查、ACK/过期/DRILL 文案审计 |
| `METRIC-001` | 北极星指标与护栏 | 固定输入数据、measurement profile、手算对照、输出快照 |

`LAB-E2E-001` 必须用一个 correlation id 串联：AstrBot actor/权限 → EventGrid CREATE → Outbox → Sidecar Job/Attempt → Terminal confirmation → Receipt → Task proposal/CAS → CLEAR → 对账。拆成互不关联的局部截图不算端到端证据。

### 22.2 完成清单

- [ ] 第 20 节所有测试套件均映射到上述 Test ID，并在 verification manifest 中为 PASS。
- [ ] `G0-PROFILE-001` 为 PASS，候选版引用的所有 profile hash 与运行证据一致。
- [ ] 不依赖 DBJD、互联网和真实硬件完成完整日常闭环。
- [ ] 从干净环境到闭环不超过 10 分钟。
- [ ] 业务链路真实经过 Canonical 账本、Outbox、MeshCAP、Sidecar 队列和 Lab Transport。
- [ ] 6 个虚拟节点使用固定 seed 可重复得到相同结果。
- [ ] 两台真实节点复跑同一输入向量和场景。
- [ ] 真机拓扑为“Sidecar 宿主 + 网关设备 A”与“Terminal Agent 宿主 + 现场设备 B”；通过该拓扑完成终端确认、Receipt proposal 和 Task proposal。
- [ ] 所有核心消息单帧且在预算内。
- [ ] 修订、重复、乱序、终态先到和同 revision 冲突按第 9 节收敛。
- [ ] 同一事实集合的不同到达顺序产生相同 EventHead/CONFLICT 结果。
- [ ] Sidecar 和节点重启后旧修订不复活。
- [ ] TTL、`CANCEL`、`CLEAR` 和自然过期语义通过不变量测试。
- [ ] 坏认证和重放产生零业务状态变更。
- [ ] key id 到设备、区域、actor 投影和允许动作的绑定通过越权测试。
- [ ] 无线 ACK 在数据、UI、通知和指标四层都不等于人员回执。
- [ ] 人员回执引用所见 revision。
- [ ] 并发认领最多一个确认负责人。
- [ ] 陈旧、越权、非当前负责人和重复 Task proposal 按状态矩阵返回确定结果。
- [ ] 任务完成不自动 CLEAR 来源事件。
- [ ] 权威来源、本地管理员、现场未核实和 DRILL 在模型与界面中可同时表达。
- [ ] AstrBot 重载不丢 Sidecar 队列和业务事实。
- [ ] 物化当前态可从事实日志重建。
- [ ] 对账结果区分已应用、重复、拒绝和冲突。
- [ ] 满队列、满磁盘、六节点碰撞和合法节点超速测试均按失败契约收敛且不静默丢事实。
- [ ] 事实转换、旧修订复活、ACK 误报和核心帧超预算均为零。
- [ ] 文案和产品说明不包含越界承诺。

只有 manifest 中所有必需 Test ID 为 PASS、证据文件存在且 hash 匹配时，才允许将本清单从设计要求标记为完成。

## 23. DBJD P1 Entry Gate

以下条件全部满足后，DBJD 才能成为正式 P1 运行依赖：

- [ ] `NormalizedEventSink v1` 已进入公开发布版本。
- [ ] schema 与版本兼容策略可公开获取。
- [ ] `CREATE/UPDATE/CANCEL/CLEAR` 固定样例齐全。
- [ ] 缺失字段、非法 revision、未知 operation 和冲突语义明确。
- [ ] AstrMesh 可以只依赖契约运行测试，不 import DBJD。
- [ ] 本机 webhook 具备 HMAC、key id、时间戳、nonce、重放窗和密钥轮换方案。
- [ ] 签名字节规范、稳定 delivery id、合法重试、重复响应和冲突响应语义已冻结。
- [ ] 相同 nonce+相同 body 返回原持久结果，相同 nonce+不同 body 被拒绝。
- [ ] 白名单来源的 `CANCEL/CLEAR` 语义通过来源专项一致性测试；缺失语义不由 AstrMesh 推断。
- [ ] HTTP 成功只表示已持久接收。
- [ ] DBJD 主流程永不等待 AstrMesh 审核、发送或回执。
- [ ] 只配置一个白名单来源、地区和灾种。
- [ ] 真实事件每个 revision 都需要人工确认。
- [ ] 自动下发只在隔离 DRILL 频道生效。
- [ ] 失败进入旁路告警和死信，不阻塞 DBJD。
- [ ] 不使用 `/ws`、`/api/events` 拼接、内部数据库或内部模块 import。

## 24. 风险登记与应对

| 风险 | 触发信号 | 应对 |
|---|---|---|
| 帧预算不足 | 最大向量接近或超过预算 | 缩减码表和文本；P0 不启用分片 |
| UI 先行绕过内核 | 页面出现无法从真实账本解释的状态 | 所有演示强制使用真实 Outbox、队列和归并器 |
| ACK 被误解 | 任一页面或通知出现“已读”映射 | 语义测试阻断发布，固定帮助文案 |
| 旧事件复活 | 终态后 EventHead 回到 ACTIVE | 墓碑、不变量测试和重启故障注入 |
| 任务双重认领 | 两个成员都显示确认负责人 | proposal/confirmed 分离，协调端条件更新 |
| 时间漂移 | 节点时间异常导致 TTL 延长 | 剩余 TTL 保守量化，时间不可信时待同步 |
| DBJD 上游不稳定 | 契约未发布或取消语义变化 | P1 Gate，不进入 P0 运行依赖 |
| 插件重载丢状态 | AstrBot 更新后任务或队列丢失 | 主事实留在 Runtime，插件只做适配与通知 |
| 本机接口越权 | 非授权进程调用发布接口 | loopback、实例凭证、动作和区域权限 |
| Lab 与真机行为分叉 | 同向量得到不同编解码结果 | 共用 MeshCAP 库、Transport Port 和黄金向量 |
| 产品被宣传成救灾系统 | 文案出现必达、获救或官方表述 | 边界文案清单和发布审查 |

## 25. 决策记录

| 决策 | 结果 | 原因 |
|---|---|---|
| 首发牵引 | EventGrid P0 | 独立验证日常用户价值，不依赖外部来源 |
| 传输语义 | 至少一次 + 幂等 | 符合断续网络现实，避免虚假 exactly-once |
| P0 部署 | 逻辑分层、物理同机 | 保留边界同时控制运维复杂度 |
| 状态模型 | 多轴事实账本 | 防止 ACK、已读、回执和任务混淆 |
| 事件更新 | 不可变修订日志 + EventHead | 审计、重放和恢复可解释 |
| 任务认领 | proposal + 单协调端确认 | P0 单网关下可确定裁决并保留离线记录 |
| 过期语义 | 派生 `expired_now=true`，不生成 CLEAR | 保护来源权威语义 |
| 文本策略 | 确定性压缩、单帧、无 LLM | 事实保真和可测试 |
| DBJD | P1 Entry Gate | 上游契约与真实事件风险尚不适合 P0 |
| 多网关/分片/联邦 | 延后且重新评审 | 会引入新的冲突、安全和协议模型 |

## 26. 术语

- 业务状态：事件在来源与 EventGrid 中的有效性状态。
- 投递事实：编译、入队、发送、无线 ACK 等链路观测。
- 终端应用确认：节点应用确认已接受指定 revision。
- 人员回执：人员主动提交的 `SEEN/SAFE/NEED`。
- 墓碑：阻止已终止事件被旧修订复活的最小持久记录。
- 归并器：在线与恢复路径共同使用的确定性事件状态计算逻辑。
- Outbox：与业务事实同事务提交、随后被 Sidecar 幂等消费的投递意图。
- DRILL：与生产事件在权限、数据和界面上隔离的演练标识。
- 已验证来源：表示来源身份与契约通过验证，不自动等于政府官方权威。

## 27. 红队回应记录

| 红队质疑 | 裁决与修改 |
|---|---|
| P0 缺失真实 Terminal Agent | 【红队-已回应】新增 7.4、11.7、ACTION_RESULT 和宿主连接真机验收边界 |
| 双账本事务与所有权冲突 | 【红队-已回应】改为 EventGrid 和 Sidecar 两次独立原子提交；Sidecar 只产出 VerifiedInboundFrame |
| 传输不可用与业务写入规则冲突 | 【红队-已回应】新增 12.6 可用性分层和 Runtime 授权投影 |
| 同 revision 冲突受输入顺序影响 | 【红队-已回应】冲突使该 revision 的全部变体失去 Head 资格，并增加排列不变量 |
| EXPIRED 与权威终态冲突 | 【红队-已回应】改为 `expired_now` 派生轴；CLEAR/CANCEL 使用独立墓碑传播 horizon |
| 无线 ACK 范围不明确 | 【红队-已回应】改为带 scope/target/firmware 的 transport ack observation，覆盖率只读 TERMINAL_CONFIRM |
| Task 陈旧命令和转派后完成未定义 | 【红队-已回应】新增 proposal/base revision/CAS 和完整 Task 状态转移矩阵 |
| 空字段、revision 溢出、短 id 碰撞和未知码表 | 【红队-已回应】新增四级字段发布矩阵与 wire fail-closed 规则 |
| 逐层失败和 durable ack 点不清 | 【红队-已回应】新增 12.7 失败契约与 ACTION_RESULT |
| 已传播事实不能靠数据库回滚 | 【红队-已回应】新增 18.5 代码、配置、数据库、wire 和业务补偿策略 |
| 身份认证未绑定授权，机密性边界不清 | 【红队-已回应】绑定 key/device/area/action，分离协调端密钥；P0 禁止人员自由文本并明确机密性边界 |
| DBJD 合法重试与重放无法区分 | 【红队-已回应】增加 canonical signature、delivery id、nonce/body 幂等和来源 operation 语义测试 |
| 只冻结帧大小，未冻结 airtime、存储和 DoS 成本 | 【红队-已回应】新增 18.4 资源预算、容量故障注入和 G0 报告 |
| P0 范围缺少可完成性证据 | 【红队-已回应】G0 增加 Terminal/HW spike；未通过前不做日历承诺，五页与六节点按 P0.1–P0.3 递进 |

### 27.1 完整性复核回应

| 完整性问题 | 裁决与修改 |
|---|---|
| Sidecar 契约只有名称 | 【已回应】新增 8.8 命令、Observation、版本、鉴权、幂等、拒绝和背压契约 |
| 两台真机拓扑不一致 | 【已回应】固定为设备 A Sidecar 网关 + 设备 B Terminal Agent，两条宿主串口 |
| Terminal Agent 缺少产品交互 | 【已回应】新增 14.6 五个紧凑视图、状态文案、无障碍和黄金旅程归属 |
| Receipt revision/更正/撤回不明 | 【已回应】改为不可变 Receipt，冻结 OBSERVE/CORRECT/RETRACT 与 supersedes 规则 |
| 北极星指标不可计算 | 【已回应】冻结 measurement profile、评估集合、截止点、分母/分子、CANCEL、迟到和冲突规则 |
| P0 DoD 缺少一体化证据 | 【已回应】新增 verification manifest、12 个 Test ID 和单 correlation id 端到端链路 |
| EXPIRED、CANCEL、CLEAR 术语冲突 | 【已回应】统一 `expired_now` 派生轴，并收紧 CANCEL/CLEAR 定义 |
| G0 数值未形成验收产物 | 【已回应】每项绑定责任角色、产物格式、通过阈值、hash 和 profile revision |
| Connector 是否形成第四套产品不明确 | 【已回应】第 16 节明确 Connector 无独立状态、UI 或无线路径 |
| 文末 G0 数量不一致 | 【已回应】删除固定数量表述，统一为“全部 G0 冻结产物” |

当前审查遗留项：无未回应的结构性问题。G0 和 P0 verification manifest 仍是进入实现与宣布 P0 完成的证据门槛，不能由本设计稿替代。

## 28. 评审结论

这份设计接受 EventGrid 的产品牵引力、协议优先路线的可靠性纪律，以及 DBJD 路线对来源契约的要求，但拒绝三者各自最危险的极端：不做脱离用户闭环的协议工程，不做绕过真实链路的 UI Demo，也不让 beta 外部接口进入 P0 关键路径。

下一阶段不是直接堆页面，而是先完成全部 G0 冻结产物，再按 P0.1 → P0.2 → P0.3 逐层交付并保留同一条端到端证据链。
