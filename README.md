# TalosBrain · 个人第二外脑（全量通用部署包）

> **外脑玩家 / Haaper 星链实验室 · TALOS 个人上下文操作系统全量部署版**  
> 一行命令在 macOS / Linux / Windows 搭出完整的本地个人第二外脑：8 大标准目录 + 4 大仿生引擎器官 + 10 大统一命令 + 多 Agent 适配器 + 本地 MCP + Obsidian 驾驶舱插件，不再在不同 AI 聊天框之间反复复制粘贴上下文。

- **语言 / Language**：简体中文 · **[English](README_EN.md)** · [![Cross-Platform CI](https://github.com/Hanhan758/talosbrain/actions/workflows/ci.yml/badge.svg)](https://github.com/Hanhan758/talosbrain/actions/workflows/ci.yml)
- **星链实验室门户**：https://hanhan758.github.io/haaper-starlink-portal/
- **开源与分发协议**：仓库脚本、模板与仿生引擎遵循 MIT License；Release 中附带的预编译 Obsidian 插件（`dist/`）供个人免费使用，源码单独保留。
- **当前架构版本**：`v1.2.0`（全量通用架构：8 大标准目录 + 11 套知识模板 + 身份/伴侣宪法脚手架 + 4 大仿生器官 + 10 大命令与本地 MCP + 跨 Agent 适配层 + Obsidian 完整预设与预编译插件 + 跨平台定时调度）

---

## 一行命令极速安装 / 原地无损升级

已安装旧版（如 `v1.1.0` / `v1.1.1`）的用户重跑同一条命令即可自动备份并无损升级，**绝不覆盖个人笔记、身份档案与插件 `data.json`**。

- **macOS / Linux**：
  ```bash
  curl -fsSL https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.sh | bash
  ```
- **Windows (PowerShell)**：
  ```powershell
  irm https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.ps1 | iex
  ```

> 默认安装至 `~/TalosBrain`（Windows 为 `%USERPROFILE%\TalosBrain`）。支持 `--target <目录>` / `-Target <目录>` 自定义路径；未安装 Python 3.11+ 时自动优雅降级为轻量浏览模式（`lite`），安装 Python 3.11+ 后解锁完整仿生引擎、多 Agent 适配层编译与本地 MCP（`full` 模式，零第三方 pip 依赖）。

---

## 全量架构包含什么？

| 层级 | 内置资产与能力 |
|---|---|
| **8 大标准目录与功能分区** | `00-收件箱`、`01-日志`（含 `晨报与梦境`）、`02-洞察`（`MOC`/`方法论`/`框架`/`决策`/`研究与验证`/`综合`）、`03-素材`（含 `.entities`）、`04-项目`（含 `架构与规划`）、`05-归档`、`06-输出`（含 `运营/流量台账`、`经营台账`）、`07-模板`（11 套标准模板） |
| **身份与 AI 伴侣宪法脚手架** | `System/Identity/`（8 份结构化空白档案：`TELOS`/`PROFILE`/`CONTEXT`/`voice-profile`/`decisions` 等）+ `System/灵魂/`（`PERSONA`/`persona-memory`，可自由命名你的 AI 伴侣）+ 自动封存的 L4 灵魂哈希锁 `soul-locks.json` |
| **纯标准库仿生引擎（零 pip 依赖）** | `bin/talos-brain`（含 Windows `bin/talos-brain.cmd`）+ `System/organs/brain_core`（心跳 `heartbeat`、睡眠代谢 `dream`、三层记忆 `memory`、全库免疫体检 `immunity/doctor`、本体与图谱索引 `ontology`） |
| **10 大统一命令与本地 MCP** | `morning` / `intake` / `analyze` / `retrieve` / `memory` / `dream` / `maintain` / `create` / `ledger` / `deliver`，安装器自动生成绑定本机路径的 `.mcp.json`（stdio MCP Server） |
| **跨 Agent 适配层（开箱即用）** | 安装时自动编译生成 `AGENTS.md`、`.claude/`（10 个斜杠命令 + 4 个物理防线 Hooks + `settings.json`）、`.cursor/rules/talos-brain.mdc`、`.agents/skills/`（10 个通用技能） |
| **Obsidian 完整视觉预设与插件** | 预编译 `talos-brain` 插件（Bento 仪表舱、10 套主题、图形统计页、默认开启底栏 AI 伴侣胶囊、语音按需自配）+ 完整 `.obsidian/graph.json` 8 域关系图谱配色预设与核心插件配置（第三方插件 `Claudian` 可按需在社区插件市场自行安装） |
| **跨平台定时调度（可选开启）** | `System/schedules/` 提供 macOS `launchd`、Linux `cron`、Windows 任务计划程序一键安装/卸载脚本，驱动每日 10:00 心跳晨报与凌晨 03:30 夜间做梦 |

---

## 10 分钟上手步骤

详细步骤见 **[START-HERE.md](START-HERE.md)**：

1. **运行上方一行安装命令**（纯小白也可选择零命令方案：复制 `vault-template/` 轻享基础目录模板）。
2. **用 Obsidian 打开 `~/TalosBrain`**：进入「设置 → 第三方插件」关闭安全模式并启用 **TalosBrain**。
3. **接入你常用的 AI 工具**：
   - **Claude Code / Cursor / Antigravity / Codex**：直接打开 `~/TalosBrain` 目录，`AGENTS.md`、斜杠命令、Skills 与本地 `talos-brain` MCP 自动生效；
   - **豆包 / DeepSeek / ChatGPT 等网页 AI**：直接复制库根目录的 `PROMPTS.md` 提示词整理碎片进 `00-收件箱/`。
4. **（可选）开启每日心跳与夜间做梦定时任务**：
   - macOS / Linux：`bash ~/TalosBrain/System/schedules/install-schedules.sh --install`
   - Windows：`powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\TalosBrain\System\schedules\windows\register-tasks.ps1"`
5. **提交实测打卡，登上三轨贡献墙**：
   - 前往 [Issues → 新建 Issue](https://github.com/Hanhan758/talosbrain/issues/new/choose) 选择 **「🚀 TalosBrain 实测打卡」** 提交体验或卡点。

---

## 本仓库目录结构

```text
talosbrain/
├── README.md                        # 本说明文档
├── START-HERE.md                    # 10 分钟搭脑上手指南
├── LICENSE                          # MIT 开源协议
├── install.sh                       # macOS / Linux 一行安装与原地无损升级脚本
├── install.ps1                      # Windows PowerShell 一行安装与原地无损升级脚本
├── scripts/
│   ├── build_release_bundle.py      # 全量通用 Release Bundle 构建与脱敏门禁打包器
│   ├── init_brain.py                # 轻量空白库初始化脚本
│   └── validate_brain.py            # 基础目录健康校验脚本
├── vault-template/                  # 轻量 4+1 空白目录模板（零依赖快速体验）
├── workflows/
│   ├── AGENTS.md                    # 轻量版跨 AI 协作协议
│   └── PROMPTS.md                   # 网页 AI 通用提示词套件
└── .github/ISSUE_TEMPLATE/          # 星链实测打卡与三轨贡献表单模板
```

---

## 参与共建（三轨贡献墙）

完成 **1 次有效实测、笔记或 PR** 即可登上 [Haaper 星链实验室贡献墙](https://hanhan758.github.io/haaper-starlink-portal/)：

- **质量守门员（`starlink:guardian`）**：在 macOS / Windows / Linux 跑通安装与体验并提交截图或卡点报告；
- **共建传播者（`starlink:evangelist`）**：补充新手 FAQ、写实战复盘或优化 `START-HERE.md`；
- **核心构建者（`starlink:builder`）**：优化安装脚本、跨平台调度、模板体系或提交改进 PR。

---

## 已验证运行环境（社区真机实测）

以下环境已由社区成员在真实机器上跑通「建库 → 写笔记 → 全库检索 / 体检」闭环（见 [星链实测打卡记录](https://github.com/Hanhan758/talosbrain/issues?q=label%3Astarlink%3Aunlock)）：

| 操作系统 | 已验证 AI 工具与客户端 | 状态 |
| :--- | :--- | :---: |
| **Windows 11 / 10**（PowerShell / CMD） | Obsidian + Codex / Antigravity / Cursor / 编码代理 | 已实测通过（5 份打卡） |
| **macOS** | Obsidian + Claude Code / Codex / 网页 AI（DeepSeek / 豆包） | 已实测通过 |
| **Linux (Ubuntu)** | `init_brain.py` / `validate_brain.py` / `install.sh` | 跨平台 CI 自动守护 |
