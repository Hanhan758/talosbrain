# TalosBrain

TalosBrain 是面向本地使用的个人知识库与上下文管理系统，归属外脑玩家 / Haaper 星链实验室的 TALOS 体系。通过一条安装命令，可在 macOS、Linux 或 Windows 上部署完整的本地知识库目录、仿生引擎、跨 Agent 适配层、本地 MCP 服务与 Obsidian 插件，避免在多个 AI 工具之间重复复制上下文。

- **语言**：简体中文 · [English](README_EN.md) · [![Cross-Platform CI](https://github.com/Hanhan758/talosbrain/actions/workflows/ci.yml/badge.svg)](https://github.com/Hanhan758/talosbrain/actions/workflows/ci.yml)
- **项目门户**：https://hanhan758.github.io/haaper-starlink-portal/
- **当前版本**：`v1.2.0`
- **许可说明**：本仓库中的脚本、模板与仿生引擎采用 MIT License；GitHub Release 附带的预编译 Obsidian 插件（`dist/`）供个人免费使用，源码单独保留。

> [!IMPORTANT]
> 请勿直接 `git clone` 本仓库后用 Obsidian 打开仓库根目录或 `vault-template/` 来获取完整功能。
>
> 本仓库仅包含安装脚本与零依赖的 4+1 轻量空白模板。包含 8 个标准目录、预编译 Obsidian 插件、10 套主题、Bento 仪表舱、仿生引擎与本地 MCP 的完整版发布在 GitHub Release 中，需通过下方安装命令获取。

## 安装与升级

运行对应系统的安装命令即可完成首次部署。已安装旧版本（如 `v1.1.0`、`v1.1.1`）的环境重新运行同一命令时，脚本会自动备份并执行原地升级，不会覆盖个人笔记、身份档案与插件的 `data.json`。

### macOS / Linux

```bash
curl -fsSL https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.sh | bash
```

### Windows（PowerShell）

```powershell
irm https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.ps1 | iex
```

默认安装路径为 `~/TalosBrain`（Windows 为 `%USERPROFILE%\TalosBrain`）。如需指定自定义目录（例如安装到 D 盘），请按如下方式传参（不要直接在 `| iex` 后追加 `-Target`）：

```bash
# macOS / Linux 指定目录
curl -fsSL https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.sh | bash -s -- --target ~/MyBrain
```

```powershell
# Windows (PowerShell 7 / 5.1) 指定目录（若旧版 PowerShell 5.1 直接管道执行报编码或策略错，可先下载到本地再运行）
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.ps1))) -Target "D:\TalosBrain"

# Windows PowerShell 5.1 稳定备选（下载为本地文件，保留 UTF-8 BOM 避免中文乱码）
Invoke-WebRequest -Uri https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.ps1 -OutFile .\install.ps1
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target "D:\TalosBrain"
```

### 运行模式说明

- **未安装 Python 3.11 及以上版本**：安装器自动降级为轻量浏览模式（`lite`）。
- **已安装 Python 3.11 及以上版本**：启用完整模式（`full`），包含仿生引擎、多 Agent 适配层编译与本地 MCP 服务，不依赖第三方 pip 包。
- **零命令轻量体验**：若仅需基础目录结构，可直接复制本仓库中的 `vault-template/` 文件夹并在 Obsidian 中打开。

## 架构组成

完整版（`v1.2.0`）包含以下模块：

| 层级 | 包含内容 |
| :--- | :--- |
| **标准目录（8 个）** | `00-收件箱`、`01-日志`（含 `晨报与梦境`）、`02-洞察`（`MOC`、`方法论`、`框架`、`决策`、`研究与验证`、`综合`）、`03-素材`（含 `.entities`）、`04-项目`（含 `架构与规划`）、`05-归档`、`06-输出`（含 `运营/流量台账`、`经营台账`）、`07-模板`（11 套标准模板） |
| **身份与 AI 伴侣脚手架** | `System/Identity/`（8 份结构化空白档案：`TELOS`、`PROFILE`、`CONTEXT`、`voice-profile`、`decisions` 等）、`System/灵魂/`（`PERSONA`、`persona-memory`，支持自定义 AI 伴侣名称）与自动封存的 L4 灵魂哈希锁 `soul-locks.json` |
| **仿生引擎（零 pip 依赖）** | 入口为 `bin/talos-brain`（Windows 为 `bin/talos-brain.cmd`）；核心位于 `System/organs/brain_core`，提供心跳（`heartbeat`）、睡眠代谢（`dream`）、三层记忆（`memory`）、全库免疫体检（`immunity/doctor`）及本体与图谱索引（`ontology`） |
| **统一命令与本地 MCP** | 提供 `morning`、`intake`、`analyze`、`retrieve`、`memory`、`dream`、`maintain`、`create`、`ledger`、`deliver` 共 10 个命令；安装器自动生成绑定本机路径的 `.mcp.json`（stdio MCP Server） |
| **跨 Agent 适配层** | 安装时自动编译生成 `AGENTS.md`、`.claude/`（10 个斜杠命令、4 个 Hooks 与 `settings.json`）、`.cursor/rules/talos-brain.mdc` 和 `.agents/skills/`（10 个通用技能） |
| **Obsidian 预设与插件** | 预编译 `talos-brain` 插件（含 Bento 仪表舱、10 套主题、图形统计页、默认开启的底栏 AI 伴侣胶囊，语音功能按需自行配置）、`.obsidian/graph.json` 8 域关系图谱配色预设与核心插件配置；第三方插件 `Claudian` 可在社区插件市场按需安装 |
| **跨平台定时调度（可选）** | `System/schedules/` 提供 macOS `launchd`、Linux `cron` 与 Windows 任务计划程序的安装和卸载脚本，用于定时执行每日 10:00 心跳晨报与凌晨 03:30 夜间代谢 |

## 快速上手

完整分步说明见 [START-HERE.md](START-HERE.md)。

1. **执行安装命令**：按上文选择对应系统的命令，将完整版部署至本地目录。
2. **在 Obsidian 中启用插件**：用 Obsidian 打开新生成的 `~/TalosBrain`（Windows 为 `%USERPROFILE%\TalosBrain`），进入「设置 → 第三方插件」，关闭安全模式并启用 TalosBrain 插件。
3. **接入常用 AI 工具**：
   - 使用 Claude Code、Cursor、Antigravity 或 Codex 时，直接打开 `~/TalosBrain` 目录，根目录下的 `AGENTS.md`、斜杠命令、Skills 与本地 `talos-brain` MCP 会自动生效。
   - 使用豆包、DeepSeek、ChatGPT 等网页 AI 时，复制根目录中的 `PROMPTS.md` 提示词整理信息，并将结果保存至 `00-收件箱/`。
4. **开启定时任务（可选）**：
   - macOS / Linux：运行 `bash ~/TalosBrain/System/schedules/install-schedules.sh --install`。
   - Windows：运行 `powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\TalosBrain\System\schedules\windows\register-tasks.ps1"`。
5. **提交实测反馈（可选）**：前往 [新建 Issue](https://github.com/Hanhan758/talosbrain/issues/new/choose)，选择「🚀 TalosBrain 实测打卡」模板提交运行结果或遇到的问题。

## 仓库目录结构

```text
talosbrain/
├── README.md                        # 中文说明文档
├── START-HERE.md                    # 10 分钟上手指南
├── LICENSE                          # MIT 开源协议
├── install.sh                       # macOS / Linux 安装与原地升级脚本
├── install.ps1                      # Windows PowerShell 安装与原地升级脚本
├── scripts/
│   ├── build_release_bundle.py      # Release 打包与脱敏检查脚本
│   ├── init_brain.py                # 轻量空白库初始化脚本
│   └── validate_brain.py            # 基础目录健康校验脚本
├── vault-template/                  # 轻量 4+1 空白目录模板（零依赖）
├── workflows/
│   ├── AGENTS.md                    # 轻量版跨 AI 协作协议
│   └── PROMPTS.md                   # 网页 AI 通用提示词模板
└── .github/ISSUE_TEMPLATE/          # 实测打卡与贡献表单模板
```

## 已验证运行环境

以下环境已由社区成员在实机上验证「建库 → 写笔记 → 全库检索 / 体检」流程（记录见 [星链实测打卡记录](https://github.com/Hanhan758/talosbrain/issues?q=label%3Astarlink%3Aunlock)）：

| 操作系统 | 已验证工具与客户端 | 验证方式与状态 |
| :--- | :--- | :--- |
| Windows 11 / 10（PowerShell / CMD） | Obsidian + Codex / Antigravity / Cursor / 编码代理 | 社区实机通过（5 份打卡） |
| macOS | Obsidian + Claude Code / Codex / 网页 AI（DeepSeek / 豆包） | 社区实机通过 |
| Linux（Ubuntu） | `init_brain.py`、`validate_brain.py`、`install.sh` | 跨平台 CI 自动检查 |

## 参与贡献

提交 1 次有效实测、文档改进或 PR 后，可列入 [Haaper 星链实验室贡献墙](https://hanhan758.github.io/haaper-starlink-portal/)。贡献分为三类：

- **质量守门员（`starlink:guardian`）**：在 macOS、Windows 或 Linux 上完成安装与运行测试，提交截图或问题报告。
- **共建传播者（`starlink:evangelist`）**：补充常见问题、撰写使用复盘或改进 `START-HERE.md`。
- **核心构建者（`starlink:builder`）**：改进安装脚本、跨平台调度、模板体系或提交功能与修复 PR。

## 架构参考：主权双脑（Sovereign Dual-Brain）

原独立仓库 `talos-sovereign-dual-brain` 已完整并入本仓库 [`docs/sovereign-dual-brain/`](docs/sovereign-dual-brain/README.md)，包含本地前置端云异构双脑架构 RFC（[`RFC-001`](docs/sovereign-dual-brain/docs/RFC-001-sovereign-dual-brain.md)）、MCP + A2A v1.0 路由配置示例、评测基准脚本与论文源码。
