# AstrMesh

[English](README.md) · **中文**

![license](https://img.shields.io/badge/license-AGPL--3.0-blue)
![status](https://img.shields.io/badge/status-technical%20reserve%20%C2%B7%20G0%20%C2%B7%20BLOCKED__HARDWARE-orange)
![python](https://img.shields.io/badge/python-%3E%3D3.12-blue)
![tests](https://img.shields.io/badge/tests-174%20passing-brightgreen)

**离线优先的事件协作，加一个确定性弱网实验室——一个独立的 Yanvo 技术储备。**

> **⚠️ 技术储备 / Technical reserve —— 按现状提供（as-is）。**
> AstrMesh 是作为一项能力被封存下来的，而不是作为一个产品发布。它停在自己的
> **G0 证据门**，并被刻意保持在 **`BLOCKED_HARDWARE`**：代码端到端可运行、174
> 个测试全绿，但没有真机射频证据加上一份独立的 Ed25519 签名审批，这道门就无法
> 通过。**绝不会伪造任何 `G0_PASS`**——被阻断的门就保持阻断，并如实说明。它
> **不是**聊天机器人插件，**也不是**正式的救灾系统。把它当作一个起点，而不是一个
> 成品。AGPL-3.0-or-later。

## 这是什么

AstrMesh 是一个独立的 Python 项目（src-layout 布局，包名 `astrmesh`），用于在
不可靠或离线的网络上做结构化、低带宽的事件协作。你有两种用法：通过它的
`astrmesh-g0` 命令行工具，或者直接 import 它的库模块。它的工程形态是：

- `astrmesh.eventgrid` —— 协作核心：规范化的事件修订版本、一个确定性合并，以及
  一个用于交接事件的原子 Outbox。相同输入产出相同结果，这正是让弱网行为在接触
  真机之前就可复现的原因。
- `astrmesh.sidecar` —— 一个独立的传输账本，与事件日志分开事务，从而让"在链路上
  发出去的"和"网格所相信的"永不混为一谈。
- `astrmesh.evidence` —— G0 清单验证器（`verify_g0_manifest`），外加 Ed25519
  审批验证。正是这一层，在签名证据没有真正核对通过之前，拒绝把一道门称为已通过。
- `astrmesh.g0` —— 候选 profile、CLI 和硬件探针。门在这里被评估，当真机射频证据
  缺席时，`BLOCKED_HARDWARE` 也从这里产生。
- `astrmesh.auth` —— 一个带默认拒绝（default-deny）授权的 actor 注册表：身份被
  显式登记，除非有一条 grant 明确说可以，否则什么都不被授权。
- `astrmesh.contracts` —— 各模块约定的、版本化的封闭 JSON Schema（G0 清单 v1 与
  签名版 v2、code tables、actor 注册表）。
- `astrmesh.storage` —— 网格与账本状态的持久化。
- `astrmesh.runtime` —— 把各个部件接在一起的运行时接线。
- `astrmesh.common` —— 上述模块共用的基础原语。

整个系统是确定性的，不需要网络、也不需要任何外部服务就能演练；它唯一刻意做不到
的事情，就是在没有真机的情况下让 G0 门通过。

## 依赖要求

- Python >= 3.12
- `cryptography`（>= 49）—— 唯一的核心依赖，用于 `astrmesh.evidence` 中的
  Ed25519 审批验证。它是在 `pyproject.toml` 中声明的硬性包依赖。
- 没有网络、没有 MCP 服务器、没有外部传输守护进程。AstrMesh 是作为一个 CLI 加一个
  可导入的库来使用的——没有什么需要去连接，也没有什么需要去托管。

## 快速开始

用 [uv](https://docs.astral.sh/uv/) 安装锁定的环境和 Git 钩子：

```bash
uv sync
uv run pre-commit install
```

运行四项必需的检查——在认定任何事情"完成"之前，它们都必须通过：

```bash
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
```

然后对候选 profile 评估 G0 门：

```bash
uv run astrmesh-g0 verify --candidate profiles/g0-candidate.json
```

它会打印一份诚实的门报告（`overall_status: BLOCKED_HARDWARE`、
`manifest_verified: False`），并**以退出码 2 结束**——这是一个非零退出，正确地
表示门被阻断，而不是运行出错。`astrmesh-g0` 工具还提供 `show`（渲染当前门视图）
和 `probe-hardware`（查看需要哪些真机证据）。

直接使用这个库，就 import 上面列出的模块，例如
`from astrmesh.evidence import verify_g0_manifest`，或 `astrmesh.eventgrid`
里的事件协作接口。

## G0 证据门

G0 是 AstrMesh 的诚实边界。一个候选 profile（`profiles/g0-candidate.json`）声明
一次真正的通过需要哪些 artifact；`astrmesh.evidence` 去验证它们，`astrmesh.g0`
报告结果。门一次报告一个 artifact 的状态——`BLOCKED_HARDWARE`、`NOT_RUN`、
`DRAFT` 等等——绝不把其中任何一个往上凑整。由于面向射频的 artifact 需要当前并不
存在的真机硬件，总体状态就是 `BLOCKED_HARDWARE`，清单也未被验证。

验证器只有对一份被独立验证的清单才会授予 `passed=True`：SHA-256 哈希全部吻合、
每个被引用的证据文件都存在、没有路径/符号链接逃逸，以及没有自我审批——
`generator` 与 `approver` 必须在受追踪的名册中解析为两个不同的活跃 actor。一次
真正的 `G0_PASS` 还额外需要两样无法走捷径的东西：

1. **真机射频证据**——从实际硬件采集，而非模拟。
2. **一份独立的、Ed25519 签名的审批**——对于签名版 `g0-manifest-v2`，这份审批
   要绑定到确切的证据字节、artifact 与候选，并针对解析出的审批者已登记的活跃公钥
   进行验证；`astrmesh.auth` 中采用默认拒绝授权，加上一把 fail-closed 的门闩，使
   未签名或未授权的审批无法翻动这道门。

在两者都齐备之前，门就保持阻断。这就是这份储备今天所处的既定状态，而代码强制执行
它，而不是把它糊弄过去。

文档——设计规范、实现计划以及记录在案的评审——都放在 `docs/superpowers/` 下。

## 许可证

AGPL-3.0-or-later —— 详见 `LICENSE`。若把修改版作为网络服务运行，AGPL 要求你向
该服务的用户提供相应的源码。

## 免责声明

AstrMesh 是一个独立的 Yanvo 技术储备，按现状提供，**不提供任何支持或稳定性
保证。** 它**不是**聊天机器人插件，**也不是**正式的救灾或应急响应系统，绝不可以
当作这类系统来部署或依赖。它停在一道被刻意阻断的 G0 门上；这里没有任何东西是经过
认证的产品，也不构成任何消息投递的运行保证。把它当作被封存的工程，使用它的一切
风险由你自己承担。
