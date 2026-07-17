<!-- Language: English (primary) · [中文](#中文) -->

# AstrMesh

> Offline-first event collaboration and a deterministic weak-network laboratory — an independent Yanvo technical reserve.

[![Python](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![Package manager: uv](https://img.shields.io/badge/deps-uv-purple.svg)](https://github.com/astral-sh/uv)
[![Checks: ruff · pyright · pytest](https://img.shields.io/badge/checks-ruff%20%C2%B7%20pyright%20%C2%B7%20pytest-green.svg)](#development)
[![Gate: G0 (pre-hardware)](https://img.shields.io/badge/gate-G0%20%C2%B7%20BLOCKED__HARDWARE-orange.svg)](#the-g0-evidence-gate)
[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](LICENSE)

AstrMesh is a standalone Python project for structured, low-bandwidth event collaboration over
unreliable or offline networks. It pairs a domain ledger (EventGrid) and a transport ledger
(Sidecar) with a deterministic virtual-network laboratory (Lab), so at-least-once delivery,
idempotency, tombstones and restart recovery can be proven before any real radio is involved.

It is **not** a chat-bot plugin, and it is **not** an official disaster-relief system. See
[Disclaimer](#disclaimer).

## Status

The project is at the **G0 evidence gate** and is deliberately held **`BLOCKED_HARDWARE`**. G0 or P0
completion is never claimed unless the required manifest is independently verified, every referenced
evidence file exists, and every recorded SHA-256 matches. A real `G0_PASS` additionally requires
on-target radio evidence and an independent Ed25519-signed approval — neither of which is fabricated
to appear "done".

```console
$ uv run astrmesh-g0 verify --candidate profiles/g0-candidate.json
# exit 2 — correctly BLOCKED_HARDWARE, no active-g0.json
```

## What's inside

- **EventGrid** — canonical event revisions, deterministic merge/conflict resolution, an append-only
  audit log and an atomic Outbox, persisted in one SQLite runtime database.
- **Sidecar** — an independently-transacted transport ledger (inbox dedup, delivery jobs, attempts,
  observations) that never shares a transaction with EventGrid.
- **Evidence / G0** — an independent manifest verifier that forbids self-certification: `generator`
  and `approver` must resolve to distinct active actors in a tracked roster, and a fail-closed latch
  blocks any PASS until a valid signed approval exists.
- **Contracts** — versioned, closed JSON Schemas for the G0 manifest (v1 and signed v2), code
  tables, the actor registry and Sidecar v0.
- **Auth** — default-deny, exact area × action × environment grants; roles never imply grants.

## Development

Install the locked environment and Git hooks:

```console
uv sync
uv run pre-commit install
```

Run the four required verification checks:

```console
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
```

## The G0 evidence gate

Before product behavior is added, AstrMesh establishes reproducible engineering evidence. The
verifier (`astrmesh.evidence.manifest`) grants `passed=True` only for an independently-verified
manifest: matching hashes, present evidence files, no path/symlink escape, no self-approval, zero
unresolved Critical/High findings, `bench_hardware` origin for hardware artifacts, and — for signed
`g0-manifest-v2` — an Ed25519 approval bound to the exact evidence bytes, artifact and candidate,
verified against the resolved approver's registered active public key.

See `docs/superpowers/` for the design specification, the implementation plan, and the recorded
Plan Exit Review.

## License

Licensed under the GNU Affero General Public License v3.0 (AGPL-3.0). See [LICENSE](LICENSE). If you
run a modified version as a network service, the AGPL requires you to offer that service's users the
corresponding source.

## Disclaimer

AstrMesh is an internal technical reserve. It is not a certified emergency-response product; do not
deploy it as one. Nothing here should be read as an operational guarantee of message delivery.

---

## 中文

> 离线优先的结构化事件协作 + 确定性弱网实验室,一个独立的 Yanvo 技术储备。

AstrMesh 是一个独立的 Python 项目,用于在不可靠或离线网络上做结构化、低带宽的事件协作。它把领域账本
(EventGrid)和传输账本(Sidecar)与一个确定性虚拟网络实验室(Lab)配在一起,让至少一次投递、幂等、
墓碑与重启恢复在接触真机之前就能被证明。

它不是聊天机器人插件,也不是正式救灾系统。

### 当前状态

项目处于 **G0 证据门**,并被刻意保持在 **`BLOCKED_HARDWARE`**。除非清单被独立验证、每个引用的证据
文件都存在、每条 SHA-256 都吻合,否则绝不宣称 G0/P0 完成。真正的 `G0_PASS` 还需要真机射频证据和一份
独立的 Ed25519 签名审批——两者都不会为了"看起来完成"而被伪造。

### 快速开始

```console
uv sync
uv run pre-commit install
uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest
```

### 许可证

采用 GNU Affero 通用公共许可证 v3.0(AGPL-3.0),见 [LICENSE](LICENSE)。若把修改版作为网络服务运行,
AGPL 要求你向该服务的用户提供相应源码。

### 免责声明

AstrMesh 是内部技术储备,不是经过认证的应急响应产品,请勿当作正式救灾系统部署。本仓库不构成任何投递
可靠性的运行保证。
