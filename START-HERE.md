# START HERE · 10 分钟搭出你的 TalosBrain 个人第二外脑

欢迎来到 **外脑玩家 / Haaper 星链实验室**！  
这份指南专为「第一次搭建个人知识库」的朋友设计——**不需要懂编程**，只要跟着下面 4 步走完，你就能在自己电脑上跑通「建库 → 写笔记 → 检索」最小闭环，还可以提交实测，帮助社区推进开源解锁。

---

## 第 1 步：用 Obsidian 打开你的空白外脑（3 分钟）

1. 如果电脑上还没有 Obsidian，先到官网免费下载安装：https://obsidian.md/
2. **选一种建库方式**：
   - **手动复制**：把基础包中的 `vault-template/` 复制到桌面或文档等位置，改名为 `MyBrain`。如果接下来要用 Claude Code、Codex、Cursor 或 Antigravity，把 `workflows/AGENTS.md` 也复制进去，放成 `MyBrain/AGENTS.md`。
   - **命令行初始化**：安装 Python 3 后，在基础包根目录（能看到 `scripts/` 的目录）选择对应命令。
   - macOS（终端）：
     ```bash
     python3 scripts/init_brain.py --target "$HOME/MyBrain"
     ```
   - Windows（PowerShell）：
     ```powershell
     python .\scripts\init_brain.py --target "$HOME\MyBrain"
     ```

   如果要放到其他位置，替换目标路径即可，例如 Windows 的 `E:\MyBrain`。请选一个还不存在的文件夹；已手动复制好模板的话，不用再跑初始化脚本。
3. 打开 Obsidian → 点击 **「打开本地仓库（Open folder as vault）」** → 选择刚刚复制或创建的 `MyBrain` 文件夹。
4. 看到左侧出现 `00-收件箱`、`01-项目`、`02-领域与知识`、`03-复盘与洞察`、`99-模板` 五个目录，第 1 步就完成了！

---

## 第 2 步：用你常用的 AI 跑通第 1 次闭环（4 分钟）

任选你手头最顺手的一种 AI 工具：

### 方式 A：使用 Claude Code / Codex / Cursor / Antigravity
1. 确认 `MyBrain` 根目录里能看到 `AGENTS.md` 和 `DIRECTORY-SPEC.md`。脚本建库会带上这两个文件；手动复制后如果缺 `AGENTS.md`，按第 1 步补上，不用重跑脚本。
2. 在你的 AI 工具中打开 `MyBrain` 目录，直接发给它这句话：
   > 请阅读根目录的 `AGENTS.md` 和 `DIRECTORY-SPEC.md`，帮我在 `00-收件箱/` 里新建一条今天的测试笔记，主题是「我为什么想搭自己的第二外脑」，然后再帮我检索整个知识库里提到「星链」或「收件箱」的内容。

### 方式 B：使用豆包 / DeepSeek / ChatGPT 等网页 AI（纯小白推荐）
1. 打开本仓库中的 [workflows/PROMPTS.md](workflows/PROMPTS.md)，复制 **「提示词 1：碎片想法整理成标准笔记」**。
2. 粘贴到你的 AI 对话框里，随便输入 3 句你最近在思考的事。
3. 把 AI 生成的 Markdown 内容复制出来，在 Obsidian 的 `00-收件箱/` 新建一篇笔记粘进去。
4. 按快捷键 `Cmd + Shift + F`（macOS）或 `Ctrl + Shift + F`（Windows）搜索笔记里的一个关键词，能秒搜出来，闭环就通了！

---

## 第 3 步：记下 1 个真实体验或卡点（2 分钟）

不需要写长篇大论，只需要记录两样东西：
- 你的目录截图（注意**不要暴露任何个人隐私、密码或客户信息**）；
- 一句真实感受：哪一步最顺滑？或者哪一步让你卡住了、看不懂？

没跑完也可以反馈，不用勾选成功打卡。打开 [三轨贡献 / 改进建议](https://github.com/Hanhan758/talosbrain/issues/new?template=contribution.yml)，选「质量守门员」，写下系统、版本（或下载来源）、建库方式、卡住的步骤和看到的提示。截图只在方便时附上，先遮住个人信息。

---

## 第 4 步：提交实测打卡，点亮贡献墙（1 分钟）

1. 已跑通「写笔记 → 检索」的同学，请填 [TalosBrain v1 实测打卡](https://github.com/Hanhan758/talosbrain/issues/new?template=unlock-checkin.yml)，提交后等待核验。
2. 如果暂时没有 GitHub 账号，也可以直接回到 [Haaper 星链实验室门户](https://hanhan758.github.io/haaper-starlink-portal/) 点击 **「复制上墙打卡」**，发到星链搭脑新手群，由志愿者帮你同步登记。

**20 份经核验的真机实测**是下一阶段的解锁目标，届时会开放高阶自动化插件和跨宿主 Skill 套件。
