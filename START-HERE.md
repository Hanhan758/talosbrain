# START HERE · 10 分钟搭出你的 TalosBrain 个人第二外脑

欢迎来到 **外脑玩家 / Haaper 星链实验室**！  
这份指南专为「第一次搭建个人知识库」的朋友设计——**不需要懂编程**，只要跟着下面 4 步走完，你就能在自己电脑上跑通「建库 → 写笔记 → 检索」最小闭环，并推进社区的开源解锁条 `+1`。

---

## 第 1 步：一键部署并打开你的外脑（3 分钟）

1. 如果电脑上还没有 Obsidian，先到官网免费下载安装：https://obsidian.md/
2. **推荐：一行命令安装全量通用版**（含 8 大标准目录、11 套模板、4 大仿生器官、10 大命令、本地 MCP 与预编译 Obsidian 插件）：
   - macOS / Linux：
     ```bash
     curl -fsSL https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.sh | bash
     ```
   - Windows (PowerShell)：
     ```powershell
     irm https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.ps1 | iex
     ```
   - Windows 指定其他盘符或目录（例如 `D:\TalosBrain`），或 PowerShell 5.1 管道报错时改用本地脚本方式：
     ```powershell
     # 指定目录（不要直接把 -Target 拼在 | iex 后面）
     & ([scriptblock]::Create((irm https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.ps1))) -Target "D:\TalosBrain"

     # PowerShell 5.1 稳定备选：先下载到本地再运行
     Invoke-WebRequest -Uri https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.ps1 -OutFile .\install.ps1
     powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target "D:\TalosBrain"
     ```
   - *如果你想先用零命令轻量基础模板，也可以直接把本仓库的 `vault-template/` 文件夹复制到桌面改名为 `MyBrain`。*
3. 打开 Obsidian → 点击 **「打开本地仓库（Open folder as vault）」** → 选择刚刚安装好的 `TalosBrain`（或 `MyBrain`）文件夹，并在「设置 → 第三方插件」关闭安全模式启用 **TalosBrain** 插件。
4. 看到完整目录结构与 Bento 仪表舱，第 1 步就完成了！

---

## 第 2 步：用你常用的 AI 跑通第 1 次闭环（4 分钟）

任选你手头最顺手的一种 AI 工具：

### 方式 A：使用 Claude Code / Codex / Cursor / Antigravity
1. 确保根目录已有 `AGENTS.md`（**一行命令全量安装版**和 `init_brain.py` 建库都会自动带好；仅手动复制旧版模板的用户才需要把本仓库 `workflows/AGENTS.md` 复制到库根目录）。
2. 在你的 AI 工具中打开你的 `TalosBrain`（或 `MyBrain`）目录，直接发给它这句话：
   > 请阅读根目录的 `AGENTS.md`，帮我在 `00-收件箱/` 里新建一条今天的测试笔记，主题是「我为什么想搭自己的第二外脑」，然后再帮我检索整个知识库里提到「星链」或「收件箱」的内容。
   *(验收标准：看到 AI 成功在 `00-收件箱/` 写入笔记，并能通过检索准确读回刚写的内容，就说明「建库 → 写笔记 → 检索」最小闭环已跑通。)*

### 方式 B：使用豆包 / DeepSeek / ChatGPT 等网页 AI（纯小白推荐）
1. 打开提示词模板，复制 **「提示词 1：碎片想法整理成标准笔记」**：
   - **一行命令安装用户**：直接打开你本地 `TalosBrain` 根目录下的 `PROMPTS.md`（例如 `D:\TalosBrain\PROMPTS.md`）；
   - **手动克隆本仓库用户**：打开仓库内的 [workflows/PROMPTS.md](workflows/PROMPTS.md)。
2. 粘贴到你的 AI 对话框里，随便输入 3 句你最近在思考的事。
3. 把 AI 生成的 Markdown 内容复制出来，在 Obsidian 的 `00-收件箱/` 新建一篇笔记粘进去。
4. 按快捷键 `Cmd + Shift + F`（macOS）或 `Ctrl + Shift + F`（Windows）搜索笔记里的一个关键词，能秒搜出来，闭环就通了！

---

## 第 3 步：准备 1 条真实体验或卡点（2 分钟）

这一步不需要在本地新建文件，直接准备两样内容，下一步填进 GitHub 实测打卡表即可：
- 你的目录截图（用于确认在不同系统和盘符下标准目录是否完整落地；注意**不要暴露任何个人隐私、密码或客户信息**）；
- 一句真实感受：哪一步最顺滑？或者哪一步让你卡住了、看不懂？

> 真实卡点比夸奖更有价值——每一个卡点都会帮后面的新人少踩一次坑。

---

## 第 4 步：提交实测打卡，点亮贡献墙（1 分钟）

1. 打开本仓库的 **[新建 Issue 页面](https://github.com/Hanhan758/talosbrain/issues/new/choose)**；
2. 选择 **「🚀 TalosBrain v1 实测打卡（解锁 +1）」**，填完提交即可；
3. 如果暂时没有 GitHub 账号，也可以直接回到 [Haaper 星链实验室门户](https://hanhan758.github.io/haaper-starlink-portal/) 点击 **「复制上墙打卡」**，发到星链搭脑新手群，由志愿者帮你同步登记。

核验通过后，星链门户的 **「分步解锁进度条」会自动 +1**，达到 **20 份真机实测** 时，我们将全开源高阶自动化插件与跨宿主 Skill 套件！
