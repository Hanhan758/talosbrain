# TalosBrain · Local-First Personal Second Brain & AI Context OS

> **Haaper Starlink Lab · Full Universal Deployment Package (`v1.2.0`)**  
> One command to set up a complete local personal second brain on **macOS / Windows / Linux**: 8 standard directories, 11 knowledge templates, 4 bionic engine organs, 10 unified commands + local stdio MCP server, multi-agent adapters (Claude Code / Codex / Cursor / Antigravity), and a pre-built Obsidian cockpit plugin.

[简体中文](README.md) · [Starlink Lab Portal](https://hanhan758.github.io/haaper-starlink-portal/) · [Quick Start (ZH)](START-HERE.md) · [Submit Verification Check-in](https://github.com/Hanhan758/talosbrain/issues/new/choose)

---

## One-Line Install & Non-Destructive Upgrade

Re-running the same command safely backs up and upgrades existing installations without overwriting personal notes, identity files, or plugin `data.json`.

- **macOS / Linux**:
  ```bash
  curl -fsSL https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.sh | bash
  ```
- **Windows (PowerShell)**:
  ```powershell
  irm https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.ps1 | iex
  ```

> Installs to `~/TalosBrain` (Windows: `%USERPROFILE%\TalosBrain`) by default. To customize the directory, use `curl -fsSL https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.sh | bash -s -- --target ~/MyBrain` on macOS/Linux, or `& ([scriptblock]::Create((irm https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.ps1))) -Target "D:\TalosBrain"` on Windows PowerShell (do not append `-Target` directly after `| iex`). Zero third-party `pip` dependencies (Python 3.11+ standard library only; gracefully falls back to `lite` browsing mode if Python is absent).

---

## What's Included

- **8 Standard Vault Domains**: `00-收件箱` (Inbox), `01-日志` (Daily & Dream Logs), `02-洞察` (Insights / MOC / Decisions), `03-素材` (Sources & `.entities`), `04-项目` (Projects), `05-归档` (Archive), `06-输出` (Outputs & Ledgers), `07-模板` (11 Templates).
- **Pure-Stdlib Bionic Engine (`bin/talos-brain`)**: Heartbeat (`heartbeat`), sleep metabolism (`dream`), 3-tier memory (`memory`), vault health doctor (`immunity/doctor`), and ontology graph (`ontology`).
- **10 Unified Commands & Local MCP**: `morning`, `intake`, `analyze`, `retrieve`, `memory`, `dream`, `maintain`, `create`, `ledger`, `deliver` — auto-generates `.mcp.json` bound to your local vault.
- **Multi-Agent Adapters Out of the Box**: Auto-compiles `AGENTS.md`, `.claude/` (10 slash commands + 4 safety hooks), `.cursor/rules/talos-brain.mdc`, and `.agents/skills/`.
- **Obsidian Cockpit Plugin & Graph Presets**: Pre-built `talos-brain` Obsidian plugin (Bento dashboard, 10 themes, visual analytics, optional companion capsule) + 8-domain graph color presets.
- **Zero-Command Starter Option**: Prefer to try the minimal 4+1 structure without running scripts? Copy `vault-template/` (includes `AGENTS.md`), rename it to `MyBrain`, and open it in Obsidian.

---

## Community-Verified Environments

Verified by real users via [Starlink Check-ins](https://github.com/Hanhan758/talosbrain/issues?q=label%3Astarlink%3Aunlock):

| OS | AI Tools Verified | Status |
| :--- | :--- | :---: |
| **Windows 11 / 10 (PowerShell 7 / CMD)** | Codex, Antigravity, Cursor, Coding Agents | Verified (5 check-ins) |
| **macOS** | Web AI (DeepSeek / Doubao), Claude Code, Codex | Verified |
| **Linux (Ubuntu CI)** | `init_brain.py`, `validate_brain.py`, `install.sh` | Automated CI |

---

## License

Repository scripts, templates, and bionic engine are released under the **MIT License**. The pre-built Obsidian plugin distributed in Releases (`dist/`) is free for personal use (source retained separately).

## Reference Architecture: Sovereign Dual-Brain

The standalone `talos-sovereign-dual-brain` specification, benchmarks, and paper sources are now unified under [`docs/sovereign-dual-brain/`](docs/sovereign-dual-brain/README.md).
