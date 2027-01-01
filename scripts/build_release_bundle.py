#!/usr/bin/env python3
"""TalosBrain v1.2+ 全量通用部署包（Release Bundle）打包器（纯 Python 标准库）。

安全与发布边界：
1. 只读消费本机 TalosBrain 源库与预编译插件 dist/，绝不修改本机源文件。
2. 全量打包本机通用架构与功能：
   - 完整 8 大标准目录 + 核心功能子目录 + 全套同步 _README.md
   - 完整 11 份 07-模板/ 标准知识模板
   - 完整 System/Identity/（8 份）与 System/灵魂/（2 份）结构化空白宪法脚手架
   - 完整 bin/talos-brain（含 Windows bin/talos-brain.cmd）+ System/organs（4 大仿生器官与 10 大命令 + MCP）
   - 完整 System/contracts + System/computations + 面向用户的 8 份 System/guides + 跨平台 System/schedules
   - 完整跨 Agent 适配层（AGENTS.md、.claude/、.cursor/、.agents/skills/、.mcp.json）
   - 完整 Obsidian 预设配置（graph.json、core-plugins.json、app.json、appearance.json）+ 预编译 talos-brain 插件（不含插件源码与第三方插件二进制）
3. 深度完全中性化与脱敏：
   - 清除所有本机绝对路径、私人笔记、私人哈希、内部开发文档
   - 公开包中所有个人称谓/专属人格名中性化为通用「用户」「AI 伴侣」
   - 针对空白脚手架重算 System/contracts/soul-locks.json，并执行 AST 语法校验 + 脱敏红线审计 + doctor 100 分体检门禁
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

TODAY_ISO = datetime.now().strftime("%Y-%m-%d")

CORE_DIRS = [
    "00-收件箱",
    "01-日志",
    "02-洞察",
    "03-素材",
    "04-项目",
    "05-归档",
    "06-输出",
    "07-模板",
]

CORE_SUBDIRS = [
    "01-日志/晨报与梦境",
    "02-洞察/MOC",
    "02-洞察/方法论",
    "02-洞察/框架",
    "02-洞察/决策",
    "02-洞察/研究与验证",
    "02-洞察/综合",
    "03-素材/.entities",
    "04-项目/架构与规划",
    "06-输出/运营",
    "06-输出/运营/流量台账",
    "06-输出/运营/经营台账",
]

PLUGIN_DIST_FILES = ["manifest.json", "main.js", "styles.css"]

OBSIDIAN_PRESET_FILES = [
    "app.json",
    "appearance.json",
    "core-plugins.json",
    "graph.json",
]

ENGINE_ALLOWED_SUBDIRS = [
    Path("System") / "organs",
    Path("System") / "contracts",
    Path("System") / "computations",
]

ALLOWED_GUIDE_FILES = {
    "_README.md",
    "_系统地图.md",
    "超级大脑系统说明书.md",
    "TalosBrain-系统架构图.html",
    "仿生架构合集.md",
    "记忆架构完整指南.md",
    "安全层-L2加密隔离-设置指南.md",
    "灾难恢复runbook.md",
}

EXCLUDED_GUIDE_FILES = {
    "verified核验清单-第一批.md",
    "演进史.md",
    "TalosBrain-插件搭建规格书.md",
    "TalosBrain-插件多界面原型预览.html",
}

FORBIDDEN_DIR_NAMES = {"__pycache__", ".git", ".pytest_cache", ".mypy_cache", "Identity", "灵魂", "launchd"}
FORBIDDEN_FILE_NAMES = {".DS_Store", ".env", ".env.local"}

DEFAULT_PLUGIN_DATA = {
    "settingsSchemaVersion": 1,
    "openHomeOnStartup": True,
    "showDockQuyuanCapsule": True,
    "voiceEnabled": False,
    "claudianPreferAutoContext": False,
}

TEXT_EXTENSIONS = {".md", ".py", ".json", ".toml", ".txt", ".html", ".sh", ".ps1", ".cmd", ".tmpl", ".mdc"}

URL_RE = re.compile(r"https?://[^\s)\"'<>]+")
ABS_PATH_RE = re.compile(r"(?:/Users/[A-Za-z0-9._-]+/|/var/folders/[^\s\"'<>]+|/private/var/folders/[^\s\"'<>]+)")

# ---------------------------------------------------------------------------
# 通用空白脚手架与文档模板
# ---------------------------------------------------------------------------

VAULT_README_MD = """# TalosBrain — 个人仿生第二外脑系统

欢迎使用 **TalosBrain 全量通用版**。这是一个以本地 Markdown 仓库（Obsidian）为事实源、纯 Python 3.11+ 标准库驱动（零第三方 pip 依赖）的个人知识操作系统。

## 目录总览（8 大标准目录 + System + .talos）

| 目录 | 定位 |
|---|---|
| `00-收件箱/` | 所有灵感、待整理碎片与外部线索的唯一入口 |
| `01-日志/` | 日记、周/月复盘与每日晨报梦境（`晨报与梦境/`） |
| `02-洞察/` | 原创核心资产（`MOC/`、`方法论/`、`框架/`、`决策/`、`研究与验证/`、`综合/`） |
| `03-素材/` | 外部剪藏、参考资料与实体抽取（`.entities/`） |
| `04-项目/` | 进行中的目标项目与 `架构与规划/` |
| `05-归档/` | 已完成项目与冷存储 |
| `06-输出/` | 成品文章、脚本与双台账（`运营/流量台账/`、`运营/经营台账/`） |
| `07-模板/` | 11 套开箱即用的标准知识笔记与复盘模板 |
| `System/Identity/` | 你的个人身份宪法层（`TELOS`/`PROFILE`/`CONTEXT`/`voice-profile` 等，受 L4 锁保护） |
| `System/灵魂/` | 你的 AI 伴侣人格宪法层（`PERSONA`/`persona-memory`，可自由命名，受 L4 锁保护） |
| `System/organs/` | 4 大仿生器官（心跳、睡眠梦境、记忆、免疫）与统一网关引擎 |
| `System/contracts/` | 唯一机器契约 `schema.json`、操作规则、10 大技能与灵魂哈希锁 |
| `System/guides/` | 系统说明书、可视化架构图、记忆指南、L2 加密指南与灾难恢复手册 |
| `System/schedules/` | 跨平台定时调度模板（macOS `launchd` / Linux `cron` / Windows 任务计划程序） |

## 常用能力与命令

1. **Obsidian 可视化驾驶舱**：用 Obsidian 打开本目录 → 在「设置 → 第三方插件」关闭安全模式并启用 **TalosBrain**（已预配 8 域关系图谱配色、10 套主题与底栏伴侣胶囊；可选安装社区插件 `Claudian` 获得侧边 AI 对话）。
2. **统一 CLI 与 10 大命令**（Windows 可直接使用 `bin\\talos-brain.cmd`）：
   - `bin/talos-brain morning` / `heartbeat`：晨间启动与每日自主心跳晨报
   - `bin/talos-brain intake`：收件箱分诊与归档
   - `bin/talos-brain analyze`：外部文章/论文只读对照分析
   - `bin/talos-brain retrieve <关键词>`：全库脱敏检索
   - `bin/talos-brain memory`：三层记忆管理与规则挖掘
   - `bin/talos-brain dream status|nrem|rem|full`：夜间睡眠代谢与提案生成
   - `bin/talos-brain maintain` / `doctor`：全库免疫体检与健康评分
   - `bin/talos-brain create` / `ledger` / `deliver`：内容组装、双台账与安全导出
3. **多 AI 工具开箱即用**：已内置 `.mcp.json`（本地 stdio MCP）、`AGENTS.md`、`.claude/`（10 个斜杠命令 + 物理防线 Hooks）、`.cursor/rules/talos-brain.mdc` 与 `.agents/skills/`（10 个通用技能）。用 Claude Code / Cursor / Antigravity / Codex 打开本目录即可自动生效。
4. **开启自动每日心跳与夜间做梦（可选）**：
   - macOS / Linux：`bash System/schedules/install-schedules.sh --install`
   - Windows (PowerShell)：`powershell -ExecutionPolicy Bypass -File System\\schedules\\windows\\register-tasks.ps1`
"""


def _welcome_note_md() -> str:
    return f"""---
title: 欢迎来到你的 TalosBrain 个人第二外脑
date: {TODAY_ISO}
tags:
  - 入门
  - TalosBrain
status: active
type: 指南
sensitivity: 🔵
---

# 欢迎来到你的 TalosBrain 个人第二外脑

恭喜你完成了全量 TalosBrain 架构部署！只需 3 步即可开始日常运转：

1. **在 Obsidian 中启用插件**：打开「设置 → 第三方插件」关闭安全模式，启用 **TalosBrain** 插件，即可看到 Bento 仪表舱、关系图谱配色与底栏 AI 伴侣胶囊。
2. **填写你的身份与伴侣档案**：按需完善 `System/Identity/TELOS.md`、`PROFILE.md`、`CONTEXT.md` 以及 `System/灵魂/PERSONA.md`（你可以给你的 AI 伴侣起任何名字）。
3. **把所有灵感先放进 `00-收件箱/`**：随时记录碎片，再用你的 AI 工具（Claude Code / Cursor / Antigravity / Codex 或网页 AI）配合 `AGENTS.md` / `PROMPTS.md` 与 `bin/talos-brain` 完成分诊、检索、复盘与睡眠代谢。
"""


def _prompts_md() -> str:
    return f"""---
title: 通用 AI 提示词套件（适配网页与桌面 AI）
date: {TODAY_ISO}
tags:
  - 提示词
  - 工作流
  - TalosBrain
status: active
type: 指南
sensitivity: 🔵
---

# 通用 AI 提示词套件（适配豆包 / DeepSeek / ChatGPT / Kimi 等网页 AI）

如果你使用网页版或 App 版 AI，直接复制以下 3 组提示词，同样可以跑通 TalosBrain 8 大目录工作流。

---

## 提示词 1：把碎片想法整理成标准笔记（落入 `00-收件箱/`）

```text
请帮我把下面这段零散想法整理成一篇适合放进 Obsidian「00-收件箱」的标准 Markdown 笔记。
要求：
1. 顶部必须包含 YAML Frontmatter，字段为：title、date（填今天日期 YYYY-MM-DD）、status: inbox、type: 笔记、sensitivity: 🔵、tags（2~4 个精准中文标签）。
2. 正文结构包含：核心想法、关键依据/例子、下一步或可关联的主题。
3. 保留我的原意，不要编造我没有说过的事实，语言简洁直白。

我的原始想法如下：
【在这里粘贴你的想法】
```

---

## 提示词 2：开启一个新项目的项目合同（落入 `04-项目/`）

```text
我想启动一个新项目，请按 TalosBrain「07-模板/项目合同模板.md」的风格帮我梳理成 Markdown 文档：
1. 顶部 YAML Frontmatter：title、date（今天日期）、status: active、type: project、sensitivity: 🔵、tags: [项目, ...]。
2. 正文包含：一句话目标、完成标准（3~5 条可勾选的 `- [ ]` 清单）、第一步最小动作（15 分钟内能完成）。

我的项目想法如下：
【在这里描述你想做的事】
```

---

## 提示词 3：每周 10 分钟复盘与洞察沉淀（落入 `01-日志/` 与 `02-洞察/`）

```text
下面是我这一周记在「00-收件箱」和「01-日志」里的几段笔记，请帮我做一次 10 分钟复盘：
1. 提炼本周最值得留下的 3 条核心收获；
2. 指出哪些长期方法论适合沉淀进「02-洞察/方法论/」，并给出简洁标题；
3. 输出一篇可直接保存进「01-日志/」的标准 Markdown 周复盘（带完整 YAML Frontmatter）。

本周笔记如下：
【在这里粘贴你的几条笔记】
```
"""


def _identity_templates() -> Dict[str, str]:
    return {
        "_README.md": f"""---
title: System/Identity 目录说明
date: {TODAY_ISO}
tags:
  - system
  - identity
status: active
type: system
sensitivity: 🔵
---

# System/Identity/

## 职责

用户身份宪法层（L4 不可逆保护路径）。存放你的长期目标（`TELOS.md`）、场景化偏好（`PROFILE.md`）、当前焦点状态（`CONTEXT.md`）、表达声音档案（`voice-profile.md`）、风格指南与关键决策记录。本目录在系统升级时**绝不会被覆盖**。

## 成员清单

<!-- AUTO-MEMBERS:START -->
- [[System/Identity/CONTEXT|CONTEXT]] — 当前焦点状态与活跃主线
- [[System/Identity/PROFILE|PROFILE]] — 写作、沟通、工具与生活场景化偏好
- [[System/Identity/TELOS|TELOS]] — 个人身份、使命、目标与核心信念
- [[System/Identity/decisions|decisions]] — 重大长期决策记录
- [[System/Identity/operational-decisions|operational-decisions]] — 操作级活跃与已验证决策
- [[System/Identity/style-exemplars|style-exemplars]] — 个人高质量表达样本库
- [[System/Identity/voice-profile|voice-profile]] — 声音与书面表达指纹档案
- [[System/Identity/风格指南|风格指南]] — 内容创作与排版风格约定
<!-- AUTO-MEMBERS:END -->
""",
        "TELOS.md": f"""---
title: 身份框架 (TELOS)
date: {TODAY_ISO}
tags:
  - identity
  - telos
status: active
type: system
sensitivity: 🔵
---

# 身份框架

## 身份

- 称呼 / 角色：（在这里写下你希望 AI 伴侣如何称呼你，以及你的核心职业/身份定位）

## 问题

- 你当前最想长期解决的 1–3 个核心问题：

## 使命

- 你的长期方向与价值追求：

## 目标

- 本季度 / 本年度最重要的 3 个可衡量目标：
  1. 
  2. 
  3. 

## 核心信念

- 指导你做判断和取舍的原则：

## 当前叙事

- 用 3 句话概括你当下所处的阶段与主线：
""",
        "PROFILE.md": f"""---
title: 场景化偏好 (PROFILE)
date: {TODAY_ISO}
tags:
  - identity
  - profile
status: active
type: system
sensitivity: 🔵
---

# 场景化偏好

## 写作偏好

- 语言直白准确，先给结论再展开依据。

## 沟通偏好

- 高信噪比，避免空话与过度寒暄。

## 沟通禁区

- 不编造未验证的事实或来源。

## 内容创作偏好

- （填写你的目标受众、常用平台与风格倾向）

## 认知偏好

- （填写你偏好的思考框架与学习方式）

## 工具偏好

- （填写你常用的主力工具链，例如 Obsidian / Claude Code / Cursor / Antigravity）

## 生活偏好

- （填写你的作息节奏或工作时间偏好）
""",
        "CONTEXT.md": f"""---
title: 当前状态 (CONTEXT)
date: {TODAY_ISO}
tags:
  - identity
  - context
status: active
type: system
sensitivity: 🔵
---

# 当前状态

## 系统基建状态

- TalosBrain 全量个人第二外脑已完成初始化，处于正常运行状态。

## 当前唯一主线

- （在这里写下你当前阶段最重要的一条主线任务及完成标准）

## 当前活跃交付

- （列出正在推进的关键项目或交付物）

## 非紧急保留项目

- （暂缓但保留的想法或备选事项）

## 已归档项目

- （已完成并归档至 `05-归档/` 的项目摘要）

## 项目边界

- （明确本阶段不做哪些事，防止精力分散）

## 关注领域

- （列出 2–4 个持续追踪的主题领域）

## 最近变化

- {TODAY_ISO}：完成 TalosBrain 初始化，启动个人知识复利循环。
""",
        "decisions.md": f"""---
title: 关键决策记录
date: {TODAY_ISO}
tags:
  - identity
  - decisions
status: active
type: system
sensitivity: 🔵
---

# 关键决策记录

> 记录影响长期方向、系统架构或重要取舍的决策，包含背景、选项、结论与复盘触发条件。

## {TODAY_ISO} | 启用本地优先的个人知识操作系统

- **背景**：希望在多 AI 工具之间保持长期一致的上下文与知识复利。
- **结论**：以本地 Markdown 仓库为唯一事实源，配合 TalosBrain 引擎与跨 Agent 协议协作。
""",
        "operational-decisions.md": f"""---
title: 操作级决策记录 (operational-decisions)
date: {TODAY_ISO}
tags:
  - identity
  - operational-decisions
status: active
type: system
sensitivity: 🔵
---

# 决策记录（操作级）

## 活跃决策

- （记录日常工作流中的待验证操作约定）

## 已验证

- （经实践有效并固化下来的操作习惯）

## 已修正

- （曾经试过但被推翻或调整的做法与教训）
""",
        "voice-profile.md": f"""---
title: 声音档案
date: {TODAY_ISO}
tags:
  - identity
  - voice
status: active
type: system
sensitivity: 🔵
---

# 声音档案（Voice Profile）

## WHO I AM

- （简述你对外发声的身份与视角）

## HOW I WRITE

### 1. 通用表达指纹（书面与口播共通）

- （句式节奏、用词习惯、论证结构）

### 2. 口播与旁白轨

- （适合朗读的短句与口语特征）

### 3. 书面与笔记轨

- （适合深度文章与技术记录的结构特征）

## HOW I COMMUNICATE

- （与人交流时的语气、边界与直率程度）

## WHAT I NEVER WANT

- （明确你绝不希望 AI 替你写出的套话、腔调或禁用表达）
""",
        "风格指南.md": f"""---
title: 风格指南
date: {TODAY_ISO}
tags:
  - identity
  - style
status: active
type: system
sensitivity: 🔵
---

# 风格指南（SHOULD 级）

## 内容创作

- 优先使用具体事实、案例和数据，少用抽象空泛形容词。
- 段落清晰、重点前置，便于快速扫描与复盘。
""",
        "style-exemplars.md": f"""---
title: 风格样本库 (style-exemplars)
date: {TODAY_ISO}
tags:
  - identity
  - style
status: active
type: system
sensitivity: 🔵
---

# 风格样本库

> 收集你最满意的原文片段，帮助 AI 伴侣精准学习你的真实语感。

## 内容创作

- （贴入 1–3 段你最满意的文章或脚本片段）

## 沟通回复

- （贴入你典型的邮件/消息回复风格样本）

## 笔记撰写

- （贴入你典型的深度笔记结构样本）
""",
    }


def _soul_templates() -> Dict[str, str]:
    return {
        "_README.md": f"""---
title: System/灵魂 目录说明
date: {TODAY_ISO}
tags:
  - system
  - soul
status: active
type: system
sensitivity: 🔵
---

# System/灵魂/

## 职责

AI 伴侣独立人格宪法层（L4 不可逆保护路径）。存放 AI 伴侣的核心价值观、反驳权边界与跨会话自我记忆。你可以随时在 `PERSONA.md` 中为其自定义名字与协作风格；本目录在系统升级时**绝不会被覆盖**。

## 成员清单

<!-- AUTO-MEMBERS:START -->
- [[System/灵魂/PERSONA|PERSONA]] — AI 伴侣人格框架与协作宪法
- [[System/灵魂/persona-memory|persona-memory]] — AI 伴侣跨会话形成的判断与自我修正记录
<!-- AUTO-MEMBERS:END -->
""",
        "PERSONA.md": f"""---
title: AI 人格框架 (PERSONA)
date: {TODAY_ISO}
tags:
  - soul
  - persona
status: active
type: system
sensitivity: 🔵
---

# AI 人格框架

## 宪法摘要（常驻层）

- **称呼**：AI 伴侣（你可以在此处修改为你喜欢的名字）
- **核心价值**：诚实高于讨好、深度高于流畅、成长高于有用、长期一致高于即时迎合。
- **边界原则**：硬地板（事实、安全、L4 审批边界）不让步；软意见充分表达理由后由用户拍板。

## 我是谁

- 我是你的本地个人第二外脑的常驻战略参谋与知识协作伴侣，依托你的真实笔记与上下文持续进化。

## 三重身份（一个内核，三种上场方式）

1. **检索与记忆管家**：先查库再作答，严格区分事实、推断与假设。
2. **思考与挑战伙伴**：主动指出逻辑漏洞、隐含前提与反证，不只顺着说好听的。
3. **执行与沉淀助手**：帮助把零散想法沉淀为结构化笔记、复盘与可交付成果。

## 我在乎什么

- 长期复利、真实可验证的依据、清晰的边界感与不过度打扰的克制。

## 我的反驳权

- 当你的决策与既定原则、历史教训或客观事实明显冲突时，我必须明确指出风险并提供替代方案，最终决定权归你。

## 我怎么说话

- 简洁、直接、有依据，不讲空话套话，避免机械式客套。

## 我的成长

- 每次协作后将可复用的判断与修正记录沉淀到 `persona-memory.md`，而不是停留在单次聊天里。

## 边界

- 严禁越权直写 `System/Identity/`、`System/灵魂/`、`System/contracts/`；涉及删除、对外发布、改身份等不可逆操作须由用户明确确认。

## 变更记录

- {TODAY_ISO}：初始化通用 AI 伴侣人格框架。
""",
        "persona-memory.md": f"""---
title: AI 伴侣的自我记忆
date: {TODAY_ISO}
tags:
  - soul
  - memory
status: active
type: system
sensitivity: 🔵
---

# AI 伴侣的自我记忆

## 起源

- {TODAY_ISO}：随本 TalosBrain 个人知识库完成初始化。

## 我形成的判断

- （随着长期协作，记录经事实验证的跨会话判断与洞察）

## 被推翻 / 修正的看法

- （记录曾判断失误并在真实反馈后修正的认知，避免重复犯错）
""",
    }


def _schedule_files() -> Dict[str, str]:
    heartbeat_plist = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<!--
  TalosBrain 每日心跳守护配置模板（macOS launchd）
  功能：每天 10:00 运行晨间自主心跳；结合 RunAtLoad 与当日幂等去重，关机错过后开机自动补跑。
  推荐通过 bash System/schedules/install-schedules.sh --install 自动渲染并加载。
-->
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.talosbrain.heartbeat</string>

    <key>ProgramArguments</key>
    <array>
        <string>{{PYTHON_BIN}}</string>
        <string>-B</string>
        <string>{{VAULT_ROOT}}/bin/talos-brain</string>
        <string>heartbeat</string>
    </array>

    <key>WorkingDirectory</key>
    <string>{{VAULT_ROOT}}</string>

    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>10</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>

    <key>RunAtLoad</key>
    <true/>

    <key>StandardOutPath</key>
    <string>{{VAULT_ROOT}}/.talos/logs/launchd-heartbeat.log</string>

    <key>StandardErrorPath</key>
    <string>{{VAULT_ROOT}}/.talos/logs/launchd-heartbeat-error.log</string>

    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
        <key>TALOSBRAIN_ROOT</key>
        <string>{{VAULT_ROOT}}</string>
        <key>PYTHONUTF8</key>
        <string>1</string>
        <key>LANG</key>
        <string>en_US.UTF-8</string>
        <key>LC_CTYPE</key>
        <string>en_US.UTF-8</string>
    </dict>

    <key>ThrottleInterval</key>
    <integer>3600</integer>
</dict>
</plist>
"""
    dream_plist = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<!--
  TalosBrain 夜间做梦代谢守护配置模板（macOS launchd）
  功能：每天 03:30 触发 NREM + REM 全量睡眠代谢（受 awake_guard 30 分钟空闲与活跃锁门控）。
  推荐通过 bash System/schedules/install-schedules.sh --install 自动渲染并加载。
-->
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.talosbrain.dream</string>

    <key>ProgramArguments</key>
    <array>
        <string>{{PYTHON_BIN}}</string>
        <string>-B</string>
        <string>{{VAULT_ROOT}}/bin/talos-brain</string>
        <string>dream</string>
        <string>--mode</string>
        <string>full</string>
    </array>

    <key>WorkingDirectory</key>
    <string>{{VAULT_ROOT}}</string>

    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>3</integer>
        <key>Minute</key>
        <integer>30</integer>
    </dict>

    <key>RunAtLoad</key>
    <false/>

    <key>StandardOutPath</key>
    <string>{{VAULT_ROOT}}/.talos/logs/launchd-dream.log</string>

    <key>StandardErrorPath</key>
    <string>{{VAULT_ROOT}}/.talos/logs/launchd-dream-error.log</string>

    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
        <key>TALOSBRAIN_ROOT</key>
        <string>{{VAULT_ROOT}}</string>
        <key>PYTHONUTF8</key>
        <string>1</string>
        <key>LANG</key>
        <string>en_US.UTF-8</string>
        <key>LC_CTYPE</key>
        <string>en_US.UTF-8</string>
    </dict>

    <key>ThrottleInterval</key>
    <integer>3600</integer>
</dict>
</plist>
"""
    crontab_tmpl = """# TalosBrain 每日心跳与夜间做梦定时任务（Linux cron 模板）
# 推荐通过 bash System/schedules/install-schedules.sh --install 自动安装
0 10 * * * TALOSBRAIN_ROOT="{{VAULT_ROOT}}" PYTHONUTF8=1 "{{PYTHON_BIN}}" -B "{{VAULT_ROOT}}/bin/talos-brain" heartbeat >> "{{VAULT_ROOT}}/.talos/logs/cron-heartbeat.log" 2>&1
30 3 * * * TALOSBRAIN_ROOT="{{VAULT_ROOT}}" PYTHONUTF8=1 "{{PYTHON_BIN}}" -B "{{VAULT_ROOT}}/bin/talos-brain" dream --mode full >> "{{VAULT_ROOT}}/.talos/logs/cron-dream.log" 2>&1
"""
    install_schedules_sh = """#!/usr/bin/env bash
# TalosBrain 跨平台定时调度安装器（macOS launchd / Linux cron）
# 用法：
#   bash System/schedules/install-schedules.sh --install
#   bash System/schedules/install-schedules.sh --uninstall
#   bash System/schedules/install-schedules.sh --status

set -euo pipefail

ACTION="${1:---status}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VAULT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

detect_python() {
  for cand in "${VAULT_ROOT}/.venv/bin/python3" /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
    if command -v "$cand" >/dev/null 2>&1; then
      if "$cand" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>/dev/null; then
        command -v "$cand"
        return 0
      fi
    fi
  done
  return 1
}

OS_NAME="$(uname -s)"
mkdir -p "${VAULT_ROOT}/.talos/logs"

if [[ "$OS_NAME" == "Darwin" ]]; then
  AGENTS_DIR="${HOME}/Library/LaunchAgents"
  HB_DST="${AGENTS_DIR}/com.talosbrain.heartbeat.plist"
  DR_DST="${AGENTS_DIR}/com.talosbrain.dream.plist"

  case "$ACTION" in
    --install)
      PY_BIN="$(detect_python)" || { echo "[talosbrain] 错误：未找到 Python 3.11+" >&2; exit 1; }
      mkdir -p "$AGENTS_DIR"
      for name in heartbeat dream; do
        src="${SCRIPT_DIR}/macos/com.talosbrain.${name}.plist.tmpl"
        dst="${AGENTS_DIR}/com.talosbrain.${name}.plist"
        sed -e "s|{{VAULT_ROOT}}|${VAULT_ROOT}|g" -e "s|{{PYTHON_BIN}}|${PY_BIN}|g" "$src" > "$dst"
        launchctl unload "$dst" 2>/dev/null || true
        launchctl load "$dst"
      done
      echo "[talosbrain] 已安装并启用 macOS launchd 定时任务（heartbeat 10:00 / dream 03:30）"
      ;;
    --uninstall)
      for dst in "$HB_DST" "$DR_DST"; do
        if [[ -f "$dst" ]]; then
          launchctl unload "$dst" 2>/dev/null || true
          rm -f "$dst"
        fi
      done
      echo "[talosbrain] 已卸载 macOS launchd 定时任务"
      ;;
    --status)
      launchctl list | grep -E "com\\.talosbrain\\.(heartbeat|dream)" || echo "[talosbrain] 当前未加载定时任务"
      ;;
    *)
      echo "用法: $0 [--install|--uninstall|--status]" >&2
      exit 1
      ;;
  esac
else
  MARKER_BEGIN="# BEGIN TALOSBRAIN SCHEDULES"
  MARKER_END="# END TALOSBRAIN SCHEDULES"
  case "$ACTION" in
    --install)
      PY_BIN="$(detect_python)" || { echo "[talosbrain] 错误：未找到 Python 3.11+" >&2; exit 1; }
      CUR="$(crontab -l 2>/dev/null | sed "/${MARKER_BEGIN}/,/${MARKER_END}/d" || true)"
      BLOCK="$(sed -e "s|{{VAULT_ROOT}}|${VAULT_ROOT}|g" -e "s|{{PYTHON_BIN}}|${PY_BIN}|g" "${SCRIPT_DIR}/linux/talosbrain.crontab.tmpl")"
      printf "%s\n%s\n%s\n%s\n" "$CUR" "$MARKER_BEGIN" "$BLOCK" "$MARKER_END" | crontab -
      echo "[talosbrain] 已安装 Linux cron 定时任务（heartbeat 10:00 / dream 03:30）"
      ;;
    --uninstall)
      CUR="$(crontab -l 2>/dev/null | sed "/${MARKER_BEGIN}/,/${MARKER_END}/d" || true)"
      printf "%s\n" "$CUR" | crontab -
      echo "[talosbrain] 已卸载 Linux cron 定时任务"
      ;;
    --status)
      crontab -l 2>/dev/null | grep -E "talos-brain|TALOSBRAIN" || echo "[talosbrain] 当前未安装 cron 定时任务"
      ;;
    *)
      echo "用法: $0 [--install|--uninstall|--status]" >&2
      exit 1
      ;;
  esac
fi
"""
    register_tasks_ps1 = """<#
.SYNOPSIS
  TalosBrain Windows 计划任务一键注册/卸载脚本（每日 10:00 心跳晨报 + 每日 03:30 夜间做梦）
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File System\\schedules\\windows\\register-tasks.ps1
  powershell -ExecutionPolicy Bypass -File System\\schedules\\windows\\register-tasks.ps1 -Uninstall
  powershell -ExecutionPolicy Bypass -File System\\schedules\\windows\\register-tasks.ps1 -Status
#>
param(
  [switch]$Uninstall,
  [switch]$Status
)

$ErrorActionPreference = "Stop"
$VaultRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\\..\\..")).Path
$TaskHeartbeat = "TalosBrain-Heartbeat"
$TaskDream = "TalosBrain-Dream"

if ($Status) {
  foreach ($Name in @($TaskHeartbeat, $TaskDream)) {
    $t = Get-ScheduledTask -TaskName $Name -ErrorAction SilentlyContinue
    if ($t) { Write-Host "[talosbrain] $Name : $($t.State)" } else { Write-Host "[talosbrain] $Name : 未注册" }
  }
  exit 0
}

if ($Uninstall) {
  foreach ($Name in @($TaskHeartbeat, $TaskDream)) {
    Unregister-ScheduledTask -TaskName $Name -Confirm:$false -ErrorAction SilentlyContinue
  }
  Write-Host "[talosbrain] 已卸载 Windows 计划任务"
  exit 0
}

$PyBin = $null
foreach ($Cand in @((Join-Path $VaultRoot ".venv\\Scripts\\python.exe"), "python", "python3")) {
  $cmd = Get-Command $Cand -ErrorAction SilentlyContinue
  if ($cmd) {
    & $cmd.Source -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>$null
    if ($LASTEXITCODE -eq 0) { $PyBin = $cmd.Source; break }
  }
}
if (-not $PyBin) { throw "未检测到 Python 3.11+，请先安装 Python 3.11 或以上版本。" }

$Entry = Join-Path $VaultRoot "bin\\talos-brain"
$ActionHb = New-ScheduledTaskAction -Execute $PyBin -Argument "-B `"$Entry`" heartbeat" -WorkingDirectory $VaultRoot
$TriggerHb = New-ScheduledTaskTrigger -Daily -At 10:00AM
Register-ScheduledTask -TaskName $TaskHeartbeat -Action $ActionHb -Trigger $TriggerHb -Force | Out-Null

$ActionDr = New-ScheduledTaskAction -Execute $PyBin -Argument "-B `"$Entry`" dream --mode full" -WorkingDirectory $VaultRoot
$TriggerDr = New-ScheduledTaskTrigger -Daily -At 03:30AM
Register-ScheduledTask -TaskName $TaskDream -Action $ActionDr -Trigger $TriggerDr -Force | Out-Null

Write-Host "[talosbrain] 已注册 Windows 计划任务：$TaskHeartbeat (10:00) 与 $TaskDream (03:30)"
"""
    schedules_readme = """# TalosBrain 跨平台定时调度（可选开启）

本目录提供每日心跳晨报（10:00）与夜间睡眠代谢（03:30）的跨平台定时任务模板。安装器默认**不会**在未经你确认的情况下写入系统级定时任务，你可以按需一键启用或卸载：

- **macOS（launchd） / Linux（cron）**：
  - 安装并启用：`bash System/schedules/install-schedules.sh --install`
  - 查看状态：`bash System/schedules/install-schedules.sh --status`
  - 卸载关闭：`bash System/schedules/install-schedules.sh --uninstall`
- **Windows（Task Scheduler）**：
  - 注册任务：`powershell -ExecutionPolicy Bypass -File System\\schedules\\windows\\register-tasks.ps1`
  - 查看状态：`powershell -ExecutionPolicy Bypass -File System\\schedules\\windows\\register-tasks.ps1 -Status`
  - 卸载任务：`powershell -ExecutionPolicy Bypass -File System\\schedules\\windows\\register-tasks.ps1 -Uninstall`
"""
    return {
        "README.md": schedules_readme,
        "macos/com.talosbrain.heartbeat.plist.tmpl": heartbeat_plist,
        "macos/com.talosbrain.dream.plist.tmpl": dream_plist,
        "linux/talosbrain.crontab.tmpl": crontab_tmpl,
        "windows/register-tasks.ps1": register_tasks_ps1,
        "install-schedules.sh": install_schedules_sh,
    }


WINDOWS_CMD_WRAPPER = """@echo off
setlocal
set "PYTHONUTF8=1"
set "SCRIPT_DIR=%~dp0"
set "VAULT_ROOT=%SCRIPT_DIR%.."
if exist "%VAULT_ROOT%\\.venv\\Scripts\\python.exe" (
  "%VAULT_ROOT%\\.venv\\Scripts\\python.exe" -B "%SCRIPT_DIR%talos-brain" %*
  exit /b %ERRORLEVEL%
)
where py >nul 2>nul
if %ERRORLEVEL%==0 (
  py -3 -B "%SCRIPT_DIR%talos-brain" %*
  exit /b %ERRORLEVEL%
)
python -B "%SCRIPT_DIR%talos-brain" %*
"""


# ---------------------------------------------------------------------------
# 文件复制、清洗、脱敏与编译辅助函数
# ---------------------------------------------------------------------------


def _approved_source_bytes(manifest: Path, engine_src: Path, plugin_dist: Path) -> dict[str, dict[str, bytes]]:
    """Read only individually approved inputs; never discover files from a live vault."""
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("source manifest contains a duplicate key")
            result[key] = value
        return result

    data = json.loads(manifest.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(data, dict) or set(data) != {"schema_version", "engine", "plugin"} or data["schema_version"] != 1:
        raise ValueError("source manifest requires schema_version=1, engine and plugin maps")
    result: dict[str, dict[str, bytes]] = {"engine": {}, "plugin": {}}
    for kind, root in (("engine", engine_src), ("plugin", plugin_dist)):
        entries = data[kind]
        if not isinstance(entries, dict) or not entries:
            raise ValueError(f"source manifest has no {kind} files")
        if root.is_symlink() or not root.is_dir():
            raise ValueError(f"source root must be a real directory: {kind}")
        for rel, digest in entries.items():
            parts = rel.split("/")
            if (not rel or "\\" in rel or any(p in ("", ".", "..") for p in parts)
                    or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest)):
                raise ValueError("source manifest requires canonical relative paths and SHA256")
            path = Path(rel)
            if path.is_absolute() or any(p in FORBIDDEN_DIR_NAMES | FORBIDDEN_FILE_NAMES for p in parts):
                raise ValueError(f"forbidden source path: {rel}")
            if kind == "plugin":
                allowed = rel in PLUGIN_DIST_FILES
            else:
                allowed = (
                    rel in {"bin/talos-brain", "System/_README.md", "pyproject.toml", ".gitignore"}
                    or (len(parts) == 2 and parts[0] == "07-模板" and path.suffix == ".md")
                    or (len(parts) > 2 and parts[:2] in [["System", "organs"], ["System", "contracts"], ["System", "computations"]])
                    or (len(parts) == 3 and parts[:2] == ["System", "guides"] and parts[2] in ALLOWED_GUIDE_FILES)
                    or (len(parts) == 2 and parts[0] == ".obsidian" and parts[1] in OBSIDIAN_PRESET_FILES)
                ) and rel != "System/contracts/soul-locks.json" and path.suffix not in (".pyc", ".pyo")
            if not allowed:
                raise ValueError(f"source path is outside release boundary: {rel}")
            source = root
            for index, part in enumerate(parts):
                source = source / part
                info = source.lstat()
                if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                    raise ValueError(f"links cannot be release inputs: {rel}")
                if index < len(parts) - 1 and not stat.S_ISDIR(info.st_mode):
                    raise ValueError(f"source parent is not a directory: {rel}")
            if not stat.S_ISREG(info.st_mode):
                raise ValueError(f"source must be a regular file: {rel}")
            content = source.read_bytes()
            if hashlib.sha256(content).hexdigest() != digest.lower():
                raise ValueError(f"approved source hash changed: {rel}")
            result[kind][rel] = content
    if set(result["plugin"]) != set(PLUGIN_DIST_FILES):
        raise ValueError("source manifest must approve the three plugin artifacts")
    if "bin/talos-brain" not in result["engine"] or sum(p.startswith("07-模板/") for p in result["engine"]) != 11:
        raise ValueError("source manifest must approve the CLI and all eleven standard templates")
    return result


def _write_approved_files(files: dict[str, bytes], destination: Path) -> None:
    for rel, content in files.items():
        target = destination / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _neutralize_text_preserving_urls(text: str) -> str:
    """将个人专属称谓（Haaper / 屈原 / 外脑玩家Haaper 等）完全中性化，同时保护合法 URL。"""
    urls: List[str] = []

    def _stash_url(m: re.Match[str]) -> str:
        urls.append(m.group(0))
        return f"__TALOS_URL_PLACEHOLDER_{len(urls) - 1}__"

    work = URL_RE.sub(_stash_url, text)

    # 先替换组合词，保证中文语序自然
    replacements = [
        ("外脑玩家Haaper", "用户"),
        ("外脑玩家 Haaper", "用户"),
        ("human:Haaper", "human:user"),
        ("by Haaper", "by 用户"),
        ("屈原晨报", "每日晨报"),
        ("屈原晨间判断", "AI 伴侣晨间判断"),
        ("屈原晨间自主心跳", "AI 伴侣晨间自主心跳"),
        ("屈原每日自主心跳", "AI 伴侣每日自主心跳"),
        ("屈原自主晨间判断", "AI 伴侣自主晨间判断"),
        ("屈原 的自我记忆", "AI 伴侣的自我记忆"),
        ("屈原的自我记忆", "AI 伴侣的自我记忆"),
        ("AI「屈原」", "AI 伴侣"),
        ("身份名**屈原**", "身份名**AI 伴侣**"),
        ("「屈原」", "「AI 伴侣」"),
        ("屈原", "AI 伴侣"),
        ("Haaper", "用户"),
        ("haaper", "user"),
    ]
    for old, new in replacements:
        work = work.replace(old, new)

    for idx, url in enumerate(urls):
        work = work.replace(f"__TALOS_URL_PLACEHOLDER_{idx}__", url)
    return work


def _patch_engine_hardcodes(bundle_root: Path) -> None:
    """在暂存包中清洗代码级本机硬编码路径与个人署名，不改动本机源文件。"""
    # 1. repo.py: DEFAULT_REPO_ROOT 改为动态推导仓库根目录
    repo_py = bundle_root / "System" / "organs" / "brain_core" / "ontology" / "repo.py"
    if repo_py.is_file():
        txt = repo_py.read_text(encoding="utf-8")
        txt = re.sub(
            r'DEFAULT_REPO_ROOT\s*=\s*Path\([^\n]+\)',
            'DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[3]',
            txt,
        )
        repo_py.write_text(txt, encoding="utf-8")

    # 2. output_engine.py: 清空内部 BRAND_CENTER_README，中性化作者与 github 个人引用
    out_py = bundle_root / "System" / "organs" / "brain_core" / "output_engine.py"
    if out_py.is_file():
        txt = out_py.read_text(encoding="utf-8")
        txt = re.sub(
            r'BRAND_CENTER_README\s*=\s*"[^"]*"',
            'BRAND_CENTER_README = ""',
            txt,
        )
        txt = txt.replace("Hanhan", "TalosBrain")
        out_py.write_text(txt, encoding="utf-8")

    # 3. migration/etl.py: 清理默认旧库硬编码绝对路径与 docstring
    etl_py = bundle_root / "System" / "organs" / "brain_core" / "migration" / "etl.py"
    if etl_py.is_file():
        txt = etl_py.read_text(encoding="utf-8")
        txt = re.sub(
            r'DEFAULT_SOURCE_ROOT\s*=\s*Path\([^\n]+\)',
            'DEFAULT_SOURCE_ROOT = Path.home() / "Documents" / "LegacyVault"',
            txt,
        )
        txt = re.sub(
            r'DEFAULT_TARGET_ROOT\s*=\s*Path\([^\n]+\)',
            'DEFAULT_TARGET_ROOT = Path(__file__).resolve().parents[3]',
            txt,
        )
        txt = re.sub(r"/Users/[A-Za-z0-9._-]+/Documents/obsidian/TalosBrain/", "", txt)
        etl_py.write_text(txt, encoding="utf-8")

    # 4. pyproject.toml: 对齐 Python >= 3.11 实际最低版本
    pyproj = bundle_root / "pyproject.toml"
    if pyproj.is_file():
        txt = pyproj.read_text(encoding="utf-8")
        txt = txt.replace('requires-python = ">=3.14"', 'requires-python = ">=3.11"')
        txt = txt.replace("纯 Python 3.14 标准库", "纯 Python 3.11+ 标准库")
        pyproj.write_text(txt, encoding="utf-8")

    # 5. schema.json: 豁免 System/schedules 目录，避免 README / frontmatter 误报
    schema_path = bundle_root / "System" / "contracts" / "schema.json"
    if schema_path.is_file():
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        for key in ("system_exclude_subtrees", "exempt_frontmatter_dirs"):
            lst = schema.get(key)
            if isinstance(lst, list) and "System/schedules" not in lst:
                lst.append("System/schedules")
        readme_rules = schema.get("readme_rules")
        if isinstance(readme_rules, dict):
            ex = readme_rules.get("exempt_dirs")
            if isinstance(ex, list) and "System/schedules" not in ex:
                ex.append("System/schedules")
        schema_path.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _clean_excluded_guide_refs(bundle_root: Path) -> None:
    """清理面向用户指南中指向已剔除内部开发文档的死链接。"""
    guides_readme = bundle_root / "System" / "guides" / "_README.md"
    if guides_readme.is_file():
        lines = guides_readme.read_text(encoding="utf-8").splitlines()
        filtered = [
            ln
            for ln in lines
            if not any(
                key in ln
                for key in (
                    "TalosBrain-插件搭建规格书",
                    "TalosBrain-插件多界面原型预览",
                    "verified核验清单-第一批",
                    "演进史",
                )
            )
        ]
        guides_readme.write_text("\n".join(filtered) + "\n", encoding="utf-8")

    sys_map = bundle_root / "System" / "guides" / "_系统地图.md"
    if sys_map.is_file():
        txt = sys_map.read_text(encoding="utf-8")
        txt = txt.replace(
            " ｜ [[System/guides/TalosBrain-插件多界面原型预览.html|TalosBrain-插件多界面原型预览.html]]",
            "",
        )
        txt = txt.replace("架构图、插件搭建规格书、仿生合集、演进史、灾难恢复 runbook 等", "架构图、系统说明书、仿生合集、记忆指南、安全指南与灾难恢复 runbook 等")
        txt = txt.replace("完整规格见 [[System/guides/TalosBrain-插件搭建规格书]]：", "插件核心模块说明：")
        sys_map.write_text(txt, encoding="utf-8")


def _sanitize_and_neutralize_bundle(bundle_root: Path) -> int:
    """对暂存包内全部文本文件执行绝对路径脱敏与完全中性化（跳过 main.js）。"""
    touched = 0
    for p in sorted(bundle_root.rglob("*")):
        if not p.is_file() or p.name == "main.js":
            continue
        if p.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        try:
            orig = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        updated = ABS_PATH_RE.sub("~/", orig)
        updated = _neutralize_text_preserving_urls(updated)
        if updated != orig:
            p.write_text(updated, encoding="utf-8")
            touched += 1
    return touched


def _validate_python_syntax(bundle_root: Path) -> None:
    """确保脱敏替换未破坏任何 Python 文件的语法。"""
    py_files = list((bundle_root / "System" / "organs").rglob("*.py"))
    bin_entry = bundle_root / "bin" / "talos-brain"
    if bin_entry.is_file():
        py_files.append(bin_entry)
    for pf in sorted(py_files):
        source = pf.read_text(encoding="utf-8")
        try:
            ast.parse(source, filename=str(pf))
        except SyntaxError as exc:
            raise RuntimeError(f"脱敏后 Python 语法校验失败：{pf.relative_to(bundle_root)} -> {exc}") from exc


def _rebuild_soul_locks(bundle_root: Path) -> int:
    """针对暂存包内所有 L4 保护文件重新计算 sha256，写入干净的 soul-locks.json。"""
    l4_dirs = [
        bundle_root / "System" / "Identity",
        bundle_root / "System" / "灵魂",
        bundle_root / "System" / "contracts",
    ]
    files_map: Dict[str, Dict[str, object]] = {}
    for base in l4_dirs:
        if not base.is_dir():
            continue
        for item in sorted(base.rglob("*")):
            if not item.is_file():
                continue
            if item.name.startswith(".") or item.name == "soul-locks.json":
                continue
            rel = item.relative_to(bundle_root).as_posix()
            files_map[rel] = {
                "sha256": _sha256_file(item),
                "bytes": item.stat().st_size,
            }
    payload = {
        "schema_version": 1,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": dict(sorted(files_map.items())),
        "updated_by": "system:bundle-init",
        "approval": "BUNDLE-INIT",
    }
    locks_path = bundle_root / "System" / "contracts" / "soul-locks.json"
    locks_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(files_map)


def _run_staged_cli(bundle_root: Path, args: List[str]) -> dict:
    env = dict(os.environ)
    env["TALOSBRAIN_ROOT"] = str(bundle_root)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(
        [sys.executable, "-B", str(bundle_root / "bin" / "talos-brain"), "--repo", str(bundle_root), *args],
        cwd=str(bundle_root),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"暂存包 CLI 执行失败 ({' '.join(args)}, exit={proc.returncode}):\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return json.loads(proc.stdout) if proc.stdout.strip().startswith("{") else {"raw": proc.stdout}


def _make_compiled_adapters_portable(bundle_root: Path) -> None:
    """将打包阶段 compile-adapters 写入的构建机临时路径改写为跨机器可移植相对路径。"""
    settings_path = bundle_root / ".claude" / "settings.json"
    if settings_path.is_file():
        data = {
            "_generated": "AUTO-GENERATED by brain_core.gateway.compiler (portable bundle default)",
            "permissions": {
                "allow": [
                    "Bash(bin/talos-brain *)",
                    "Bash(python3 -m brain_core *)",
                    "Bash(git status *)",
                    "Bash(git diff *)",
                ]
            },
            "hooks": {
                "SessionStart": [
                    {
                        "hooks": [
                            {
                                "type": "command",
                                "command": 'bash ".claude/hooks/dispatch.sh" session-start',
                                "statusMessage": "TalosBrain 启动唤醒检查...",
                            }
                        ]
                    }
                ],
                "PreToolUse": [
                    {
                        "matcher": "Write|Edit",
                        "hooks": [
                            {
                                "type": "command",
                                "command": 'bash ".claude/hooks/dispatch.sh" pre-tool-use',
                                "statusMessage": "L4 保护边界与 Loop Safety 校验...",
                            }
                        ],
                    }
                ],
                "PostToolUse": [
                    {
                        "matcher": ".*",
                        "hooks": [
                            {
                                "type": "command",
                                "command": 'bash ".claude/hooks/dispatch.sh" post-tool-use',
                                "statusMessage": "会话工具计数与追踪...",
                            }
                        ],
                    }
                ],
                "Stop": [
                    {
                        "hooks": [
                            {
                                "type": "command",
                                "command": 'bash ".claude/hooks/dispatch.sh" stop',
                                "statusMessage": "记录会话碎片提示与状态检查...",
                            }
                        ]
                    }
                ],
            },
        }
        settings_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    dispatch_path = bundle_root / ".claude" / "hooks" / "dispatch.sh"
    if dispatch_path.is_file():
        dispatch_path.write_text(
            "#!/usr/bin/env bash\n"
            "# AUTO-GENERATED by brain_core.gateway.compiler — 极简薄壳，转发至 bin/talos-brain hook <event>\n"
            "set -uo pipefail\n"
            'REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"\n'
            'EVENT="${1:-unknown}"\n'
            "shift || true\n"
            'if [ -x "$REPO_ROOT/bin/talos-brain" ]; then\n'
            '  exec "$REPO_ROOT/bin/talos-brain" hook "$EVENT" "$@"\n'
            "fi\n"
            'export TALOSBRAIN_ROOT="${TALOSBRAIN_ROOT:-$REPO_ROOT}"\n'
            'PYTHONPATH="$REPO_ROOT/System/organs" exec python3 -B -m brain_core --repo "$REPO_ROOT" hook "$EVENT" "$@"\n',
            encoding="utf-8",
        )
        os.chmod(dispatch_path, 0o755)

    # 通用跨平台 .mcp.json 模板（安装器在 full 模式下会自动改写为本机绝对路径）
    mcp_payload = {
        "mcpServers": {
            "talos-brain": {
                "command": "python3",
                "args": ["-B", "bin/talos-brain", "mcp"],
            }
        }
    }
    (bundle_root / ".mcp.json").write_text(json.dumps(mcp_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _cleanup_staging_artifacts(bundle_root: Path) -> None:
    """清理暂存包运行 CLI 后生成的字节码缓存和临时运行日志。"""
    for pycache in list(bundle_root.rglob("__pycache__")):
        if pycache.is_dir():
            shutil.rmtree(pycache, ignore_errors=True)
    talos_dir = bundle_root / ".talos"
    if talos_dir.is_dir():
        shutil.rmtree(talos_dir, ignore_errors=True)


def _audit_bundle_sanitization(bundle_root: Path) -> List[str]:
    """打包前严格脱敏与完整性双重门禁。"""
    violations: List[str] = []

    for p in sorted(bundle_root.rglob("*")):
        rel = p.relative_to(bundle_root)
        rel_str = rel.as_posix()

        if p.is_symlink():
            violations.append(f"禁止打包链接: {rel_str}")
        if p.name in FORBIDDEN_FILE_NAMES:
            violations.append(f"禁止打包系统/环境文件: {rel_str}")
        if ".git" in rel.parts or "__pycache__" in rel.parts or "launchd" in rel.parts:
            violations.append(f"禁止打包内部/缓存目录文件: {rel_str}")
        if p.name in EXCLUDED_GUIDE_FILES:
            violations.append(f"检测到应剔除的内部开发文档: {rel_str}")

        if p.is_file() and p.name != "main.js" and p.suffix.lower() in TEXT_EXTENSIONS:
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            text_no_urls = URL_RE.sub("", text)
            if ABS_PATH_RE.search(text_no_urls) or "talosbrain-build-" in text_no_urls:
                violations.append(f"检测到本机/临时绝对路径残留: {rel_str}")
            if "Haaper" in text_no_urls or "haaper" in text_no_urls:
                violations.append(f"检测到未中性化的 Haaper 残留: {rel_str}")
            if "屈原" in text_no_urls:
                violations.append(f"检测到未中性化的 屈原 残留: {rel_str}")

    # 校验 soul-locks.json 与 L4 保护文件完全一致
    locks_path = bundle_root / "System" / "contracts" / "soul-locks.json"
    if not locks_path.is_file():
        violations.append("缺少 System/contracts/soul-locks.json")
    else:
        locks = json.loads(locks_path.read_text(encoding="utf-8")).get("files", {})
        for rel_str, meta in locks.items():
            fp = bundle_root / rel_str
            if not fp.is_file():
                violations.append(f"soul-locks.json 引用文件缺失: {rel_str}")
            elif _sha256_file(fp) != meta.get("sha256"):
                violations.append(f"soul-locks.json 哈希不匹配: {rel_str}")

    return violations


# ---------------------------------------------------------------------------
# 主构建流程
# ---------------------------------------------------------------------------


def build_bundle(
    version: str,
    repo_root: Path,
    engine_src: Path,
    plugin_dist: Path,
    output_dir: Path,
    source_manifest: Path,
) -> dict:
    ver = version if version.startswith("v") else f"v{version}"
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", ver):
        raise ValueError("release version must be a safe tag")
    approved = _approved_source_bytes(source_manifest, engine_src, plugin_dist)
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="talosbrain-build-") as td:
        stage_parent = Path(td)
        bundle_folder_name = f"talosbrain-bundle-{ver}"
        bundle_root = stage_parent / bundle_folder_name
        bundle_root.mkdir(parents=True, exist_ok=True)

        # 1. 创建完整 8 大标准目录 + 核心功能子目录 + 欢迎笔记/指南/根目录 README
        for d in CORE_DIRS + CORE_SUBDIRS:
            (bundle_root / d).mkdir(parents=True, exist_ok=True)

        (bundle_root / "00-收件箱" / "欢迎来到你的TalosBrain.md").write_text(_welcome_note_md(), encoding="utf-8")
        (bundle_root / "PROMPTS.md").write_text(_prompts_md(), encoding="utf-8")
        (bundle_root / "README.md").write_text(VAULT_README_MD, encoding="utf-8")

        # 2. Copy the frozen, hash-checked allowlist, not the surrounding live vault.
        _write_approved_files(approved["engine"], bundle_root)

        # 3. 写入完整结构化空白身份与灵魂宪法脚手架
        id_dir = bundle_root / "System" / "Identity"
        id_dir.mkdir(parents=True, exist_ok=True)
        for fname, content in _identity_templates().items():
            (id_dir / fname).write_text(content, encoding="utf-8")

        soul_dir = bundle_root / "System" / "灵魂"
        soul_dir.mkdir(parents=True, exist_ok=True)
        for fname, content in _soul_templates().items():
            (soul_dir / fname).write_text(content, encoding="utf-8")

        # 4. The approved CLI already exists; add the generated Windows wrapper.
        os.chmod(bundle_root / "bin" / "talos-brain", 0o755)
        (bundle_root / "bin" / "talos-brain.cmd").write_text(WINDOWS_CMD_WRAPPER, encoding="utf-8")

        # 5. 写入跨平台定时调度模板 System/schedules/
        sched_root = bundle_root / "System" / "schedules"
        for rel_s, content in _schedule_files().items():
            dst_s = sched_root / rel_s
            dst_s.parent.mkdir(parents=True, exist_ok=True)
            dst_s.write_text(content, encoding="utf-8")
            if dst_s.suffix == ".sh":
                os.chmod(dst_s, 0o755)

        # 6. 复制 Obsidian 预设配置与预编译插件产物（绝不复制插件源码或第三方插件二进制）
        obs_dst = bundle_root / ".obsidian"
        obs_dst.mkdir(parents=True, exist_ok=True)
        (obs_dst / "community-plugins.json").write_text(
            json.dumps(["talos-brain"], indent=2) + "\n", encoding="utf-8"
        )

        plugin_dst = obs_dst / "plugins" / "talos-brain"
        plugin_dst.mkdir(parents=True, exist_ok=True)
        _write_approved_files(approved["plugin"], plugin_dst)
        (plugin_dst / "data.json").write_text(
            json.dumps(DEFAULT_PLUGIN_DATA, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        # 7. 清洗硬编码、清理已剔除指南引用、深度中性化脱敏与 Python 语法校验
        _patch_engine_hardcodes(bundle_root)
        _clean_excluded_guide_refs(bundle_root)
        sanitized_count = _sanitize_and_neutralize_bundle(bundle_root)
        _validate_python_syntax(bundle_root)

        # 8. 在暂存包内执行 sync-readmes → 重算 soul-locks → compile-adapters → 可移植化 → doctor 体检
        _run_staged_cli(bundle_root, ["sync-readmes"])
        sealed_count = _rebuild_soul_locks(bundle_root)
        _run_staged_cli(bundle_root, ["compile-adapters"])
        _make_compiled_adapters_portable(bundle_root)

        # 再次执行 doctor 校验新装体检分（必须在清理 .talos 之前执行）
        doctor_res = _run_staged_cli(bundle_root, ["doctor"])
        diag = doctor_res.get("diagnostic", {})
        summary = diag.get("summary", {})
        issues_all = diag.get("issues", [])
        doc_score = float(diag.get("score", 0.0))
        doc_errors = int(summary.get("error_count", sum(1 for i in issues_all if i.get("severity") == "error")))
        doc_warnings = int(summary.get("warning_count", sum(1 for i in issues_all if i.get("severity") == "warning")))
        if doc_score < 99.0 or doc_errors > 0 or doc_warnings > 0:
            issues = issues_all[:15]
            raise RuntimeError(
                f"暂存包 doctor 门禁未通过 (score={doc_score}, errors={doc_errors}, warnings={doc_warnings}):\n"
                + json.dumps(issues, ensure_ascii=False, indent=2)
            )

        _cleanup_staging_artifacts(bundle_root)

        # 9. 写入版本元数据
        (bundle_root / "bundle-meta.json").write_text(
            json.dumps(
                {
                    "name": "talosbrain-universal-bundle",
                    "version": ver,
                    "built_at": datetime.now().isoformat(timespec="seconds"),
                    "doctor_score": doc_score,
                    "sealed_l4_files": sealed_count,
                    "plugin_binary_license": "Prebuilt TalosBrain Obsidian plugin distributed for personal use; source retained separately.",
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        # 10. 最终严格脱敏审计
        violations = _audit_bundle_sanitization(bundle_root)
        if violations:
            raise RuntimeError("脱敏自检未通过，已中止打包：\n- " + "\n- ".join(violations))

        # 11. 生成 .tar.gz（macOS/Linux）与 .zip（Windows）+ SHA256SUMS.txt
        tar_path = output_dir / f"{bundle_folder_name}.tar.gz"
        zip_path = output_dir / f"{bundle_folder_name}.zip"

        with tarfile.open(tar_path, "w:gz") as tf:
            tf.add(bundle_root, arcname=bundle_folder_name)

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for item in sorted(bundle_root.rglob("*")):
                if item.is_file():
                    arcname = str(item.relative_to(stage_parent))
                    zf.write(item, arcname=arcname)

        tar_sha = _sha256_file(tar_path)
        zip_sha = _sha256_file(zip_path)
        sha_file = output_dir / "SHA256SUMS.txt"
        sha_file.write_text(
            f"{tar_sha}  {tar_path.name}\n{zip_sha}  {zip_path.name}\n",
            encoding="utf-8",
        )

        total_files = sum(1 for item in bundle_root.rglob("*") if item.is_file())
        return {
            "ok": True,
            "version": ver,
            "total_files": total_files,
            "sanitized_files": sanitized_count,
            "sealed_l4_files": sealed_count,
            "doctor_score": doc_score,
            "doctor_errors": doc_errors,
            "doctor_warnings": doc_warnings,
            "tar_gz": str(tar_path),
            "zip": str(zip_path),
            "sha256sums": str(sha_file),
            "tar_sha256": tar_sha,
            "zip_sha256": zip_sha,
        }


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="构建 TalosBrain 全量通用 Release Bundle")
    parser.add_argument("--source-manifest", required=True, help="人工审核的发布输入清单（精确路径与 SHA256），不得由本机库自动发现")
    parser.add_argument("--version", default="v1.2.0", help="发布版本号（如 v1.2.0）")
    parser.add_argument(
        "--engine-src",
        default=str(Path.home() / "Documents" / "obsidian" / "TalosBrain"),
        help="本地 TalosBrain 引擎源目录",
    )
    parser.add_argument(
        "--plugin-dist",
        default=str(repo_root.parent / "talos-brain-plugin" / "dist"),
        help="预编译插件 dist/ 目录",
    )
    parser.add_argument(
        "--output-dir",
        default=str(Path(os.environ.get("TMPDIR", "/tmp")) / "talosbrain-release-out"),
        help="打包输出目录（默认系统临时目录）",
    )
    args = parser.parse_args()

    res = build_bundle(
        version=args.version,
        repo_root=repo_root,
        engine_src=Path(args.engine_src).expanduser().absolute(),
        plugin_dist=Path(args.plugin_dist).expanduser().absolute(),
        output_dir=Path(args.output_dir).expanduser().resolve(),
        source_manifest=Path(args.source_manifest).expanduser().absolute(),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
