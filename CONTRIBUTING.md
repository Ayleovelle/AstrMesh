<!-- markdownlint-disable MD029 -->
# 🤝 为 AstrMesh 做出贡献

感谢您有兴趣为 **AstrMesh**（一个独立的离线优先事件协作与确定性弱网实验室 Python 库）做出贡献！无论是修复 Bug，添加新功能，还是改进文档，您的每一次贡献都能让这个项目变得更好。

为了营造一个开放和热情的社区环境，我们采用了 [贡献者契约](CODE_OF_CONDUCT.md) 作为我们的行为准则。请确保您在参与贡献之前，已经阅读并同意遵守它。

在参与贡献之前，请仔细阅读以下指南：

## 📄 提交 Issue

### 🐛 报告 Bug

如果您在使用过程中发现了 Bug，请通过提交 [**Bug 报告**](../../issues/new?template=bug_report.yml) 来帮助我们。请在提交 Issue 之前：

1. **搜索现有 Issue**：检查是否已经有人报告过类似的问题。
2. **更新到最新版本**：确保您使用的是 AstrMesh 的最新版本，问题可能已经在新版本中修复。

### ✨ 提出功能建议 (Feature)

如果您对 AstrMesh 的库 API、`astrmesh-g0` 命令行或证据/契约模型有任何绝妙的想法，欢迎通过提交 [**功能建议**](../../issues/new?template=feature_request.yml) 来与我们分享。请详细描述您的想法和它的使用场景。

### ❓ 使用咨询 / 问题讨论 (Discussion)

如果您暂时不能确定这是否是 AstrMesh 的 Bug，或者希望就库/CLI 用法、G0 候选与清单验证思路、`astrmesh-g0 probe-hardware` 硬件探针排查等问题先进行讨论，欢迎提交 [**使用咨询 / 问题讨论**](../../issues/new?template=discussion.yml)。

### 📚 文档改进建议 (Docs)

如果您发现 README（`README.md` 英文版与 `README.zh-CN.md` 中文版）、`docs/superpowers/` 下的规格/计划/评审、API 文档或示例存在错误、缺失或表述不清的问题，欢迎提交 [**文档改进建议**](../../issues/new?template=docs.yml) 帮助我们持续完善文档体验。

### 🎨 设计 / 交互建议 (Design)

如果您对库 API 形状、模块划分与命名（`eventgrid` / `sidecar` / `evidence` / `g0` / `auth` / `contracts`）、契约 JSON Schema 设计或 `astrmesh-g0` 子命令的使用体验有改进想法，欢迎提交 [**设计 / 交互建议**](../../issues/new?template=design.yml) 与我们讨论。

## 💻 代码贡献

我们非常欢迎您直接通过代码来改进这个项目！**对于新功能的添加，请先通过 Issue 讨论。**

标准的贡献流程如下：

### 开发环境准备

0. 确保你要 `开发的功能` 或 `修复的问题` 没有与现有的最新进度重复。
1. Fork 本仓库到您的 GitHub 账号。
2. 克隆您的 Fork 仓库到本地：

    ```bash
    git clone https://github.com/your-username/astrmesh.git
    cd astrmesh
    ```

3. 确保您已安装 Python 3.12+。
4. 安装锁定环境并配置 Git 钩子（使用 [uv](https://docs.astral.sh/uv/)）：

    ```bash
    uv sync
    uv run pre-commit install
    ```

    `uv sync` 会按 `uv.lock` 装好核心依赖（`cryptography`，用于 Ed25519 签名审批校验）与 `dev` 依赖组（`ruff`、`pyright`、`pytest`、`pre-commit`）。`pre-commit install` 让四项检查在每次提交前本地自动运行。

### 代码风格

为了保持代码的一致性和可读性，请遵循以下规范：

- **格式化与检查**：使用 `ruff` 进行代码格式化和静态检查，与 CI 保持一致：

    ```bash
    uv run ruff check .
    uv run ruff format --check .
    ```

- **类型注解**：尽可能为函数和类添加 Python 类型提示 (Type Hints)，并保持 `uv run pyright` 通过。
- **文档字符串**：为模块、类和函数编写清晰的 Docstring。

### 运行测试

提交前请在本地跑通与 CI 完全一致的 **四项检查**：

```bash
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
```

测试覆盖 `eventgrid`（规范事件修订、确定性合并、Outbox）、`sidecar`（独立事务的传输账本）、`evidence` / `g0`（清单验证器、Ed25519 审批、候选画像、硬件探针）、`auth`（行为者注册表、默认拒绝授权）、`contracts` / `storage` / `runtime` / `common` 等模块。G0 门在无硬件时是有意关闭的：

```bash
uv run astrmesh-g0 verify --candidate profiles/g0-candidate.json
# 退出码 2 —— 正确的 BLOCKED_HARDWARE，绝不伪造 G0_PASS
```

### 提交 Pull Request (PR)

1. **创建分支**：从 `main` 创建一个新的功能分支。

    ```bash
    git checkout -b feat/your-feature-name
    # 或者
    git checkout -b fix/your-bug-fix
    ```

2. **提交更改**

- 编写代码并提交。我们鼓励您使用 AI 进行编码辅助，但请进行基本的 Review，并确保你知道自己在改什么。
- 提交更改时，请撰写清晰、描述性的提交信息，推荐遵循 [Conventional Commits](https://www.conventionalcommits.org/)（约定式提交规范），并与本仓现有提交历史的语言风格（英文）保持一致：
  - `feat`: 新功能
  - `fix`: 修复 Bug
  - `docs`: 文档变更
  - `style`: 代码格式调整（不影响逻辑）
  - `refactor`: 代码重构
  - `perf`: 性能优化
  - `chore`: 杂务

3. **推送到远程**：

    ```bash
    git push origin feat/your-feature-name
    ```

4. **发起 PR**：在 GitHub 上发起 Pull Request，指向 `main` 分支，参照 PR 模板详细描述您的更改内容和目的。如果您的更改涉及公共 API（如 `astrmesh.evidence` / `astrmesh.eventgrid` / `astrmesh.g0` / `astrmesh.auth`）或用户可见行为，请同步更新两份 README（`README.md` 英文版 + `README.zh-CN.md` 中文版，需保持一致）与 `CHANGELOG.md`。
5. **代码审查**：等待维护者审查您的代码。如果有修改建议，请及时响应并更新代码。

> [!TIP]
> 提交 PR 前和进行开发时与仓库维护者提前交流可以提高你的 PR 被合并的概率 :)

## 📝 文档贡献

文档与代码同样重要。`README.md`（英文，主）与 `README.zh-CN.md`（中文全译）是双语同步维护的；如果您发现其中任一份（或 `CHANGELOG.md`、`docs/superpowers/` 下的规格与评审）有错别字、表述不清、过时内容，或两份 README 之间出现了不一致，欢迎直接提交 PR 进行修正。

---

## ❤️ 致谢

感谢所有为 AstrMesh 做出任何形式贡献的个人与团体。AstrMesh 是一个独立的 Yanvo 技术储备，既不是聊天机器人插件，也不是官方救灾系统——我们把每一份贡献都视作让它在真实弱网环境到来之前先被证明可靠的一块砖。
