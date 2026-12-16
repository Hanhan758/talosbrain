<#
.SYNOPSIS
  TalosBrain Windows PowerShell 一行安装与原地无损升级脚本（全量架构版）
.EXAMPLE
  irm https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.ps1 | iex
  .\install.ps1 -Target "$env:USERPROFILE\TalosBrain" -Version latest -Json
#>
param(
  [string]$Target = "$env:USERPROFILE\TalosBrain",
  [string]$Version = "latest",
  [switch]$Upgrade,
  [string]$BundleFile = "",
  [switch]$Json
)

$ErrorActionPreference = "Stop"
$Repo = "Hanhan758/talosbrain"

function Write-Log([string]$Message) {
  if (-not $Json) { Write-Host "[talosbrain] $Message" }
}

function Fail-Out([string]$Message) {
  if ($Json) {
    @{ ok = $false; error = $Message } | ConvertTo-Json -Compress
  } else {
    Write-Error "[talosbrain] $Message"
  }
  exit 1
}

$TargetDir = [System.IO.Path]::GetFullPath($Target)
$IsUpgrade = $false

if ((Test-Path $TargetDir) -and ((Get-ChildItem -Force $TargetDir | Measure-Object).Count -gt 0)) {
  if (Test-Path (Join-Path $TargetDir ".talos\manifest.json")) {
    $IsUpgrade = $true
  } else {
    Fail-Out "目标目录 $TargetDir 已存在文件且不是 TalosBrain 托管库，已中止以防覆盖。请换一个新目录。"
  }
}

$TmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("talosbrain-install-" + [System.Guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null

try {
  $ArchivePath = ""
  $ResolvedVersion = $Version

  if ($BundleFile) {
    if (-not (Test-Path $BundleFile)) { Fail-Out "本地部署包不存在：$BundleFile" }
    $ArchivePath = (Resolve-Path $BundleFile).Path
    $ResolvedVersion = [System.IO.Path]::GetFileNameWithoutExtension($ArchivePath) -replace '^talosbrain-bundle-', ''
  } else {
    $ApiUrl = if ($Version -eq "latest") { "https://api.github.com/repos/$Repo/releases/latest" } else { "https://api.github.com/repos/$Repo/releases/tags/$Version" }
    Write-Log "正在查询 GitHub Release ($Version)..."
    $Rel = Invoke-RestMethod -Uri $ApiUrl -Headers @{ "User-Agent" = "talosbrain-installer/1.2" }
    $ResolvedVersion = $Rel.tag_name
    if ($ResolvedVersion -cnotmatch '^[A-Za-z0-9][A-Za-z0-9._-]*$') { Fail-Out "Release tag 缺失或不明确" }
    $BundleName = "talosbrain-bundle-$ResolvedVersion.zip"
    $ZipAssets = @($Rel.assets | Where-Object { $_.name -ceq $BundleName })
    $ShaAssets = @($Rel.assets | Where-Object { $_.name -ceq 'SHA256SUMS.txt' })
    if ($ZipAssets.Count -ne 1 -or $ShaAssets.Count -ne 1) { Fail-Out "Release 缺少唯一的精确部署包或 SHA256SUMS.txt" }
    $ZipAsset = $ZipAssets[0]
    $ShaAsset = $ShaAssets[0]
    $DownloadBase = "https://github.com/$Repo/releases/download/$ResolvedVersion"
    if ($ZipAsset.browser_download_url -cne "$DownloadBase/$BundleName" -or
        $ShaAsset.browser_download_url -cne "$DownloadBase/SHA256SUMS.txt") { Fail-Out "Release 资源地址与版本/文件名不一致" }

    $ArchivePath = Join-Path $TmpDir $BundleName
    Write-Log "正在下载 $BundleName..."
    Invoke-WebRequest -Uri $ZipAsset.browser_download_url -OutFile $ArchivePath
    $ShaPath = Join-Path $TmpDir "SHA256SUMS.txt"
    Invoke-WebRequest -Uri $ShaAsset.browser_download_url -OutFile $ShaPath
    $Entries = @(Get-Content $ShaPath | Where-Object {
      $Fields = $_.Trim() -split '\s+'
      $Fields.Count -ge 2 -and ($Fields[1] -ceq $BundleName -or $Fields[1] -ceq "*$BundleName")
    })
    if ($Entries.Count -ne 1) { Fail-Out "部署包必须有唯一、精确匹配的 SHA256 摘要" }
    $Fields = $Entries[0].Trim() -split '\s+'
    if ($Fields.Count -ne 2 -or $Fields[0] -notmatch '^[0-9a-fA-F]{64}$') { Fail-Out "部署包 SHA256 摘要格式不正确" }
    $Expected = $Fields[0].ToLowerInvariant()
    $Actual = (Get-FileHash -Algorithm SHA256 $ArchivePath).Hash.ToLowerInvariant()
    if ($Actual -ne $Expected) { Fail-Out "SHA256 校验失败，文件可能已损坏" }
    Write-Log "SHA256 校验通过"

  }

  $ExtractDir = Join-Path $TmpDir "extracted"
  Expand-Archive -Path $ArchivePath -DestinationPath $ExtractDir -Force
  $FirstDir = Get-ChildItem -Directory $ExtractDir | Select-Object -First 1
  $SrcRoot = if ($FirstDir) { $FirstDir.FullName } else { $ExtractDir }

  $PreservedSoulLocks = ""
  if ($IsUpgrade) {
    $Ts = Get-Date -Format "yyyyMMdd-HHmmss"
    $BackupPath = Join-Path $TargetDir ".talos\backups\$Ts"
    New-Item -ItemType Directory -Path $BackupPath -Force | Out-Null
    foreach ($Rel in @(".obsidian\plugins\talos-brain", "System\organs", "System\contracts", "System\guides", "System\computations", "System\schedules", "bin")) {
      $SrcCur = Join-Path $TargetDir $Rel
      if (Test-Path $SrcCur) {
        $DstCur = Join-Path $BackupPath $Rel
        New-Item -ItemType Directory -Path (Split-Path $DstCur -Parent) -Force | Out-Null
        Copy-Item -Recurse -Force $SrcCur $DstCur
      }
    }
    $UserLocks = Join-Path $TargetDir "System\contracts\soul-locks.json"
    if (Test-Path $UserLocks) {
      $LocksRaw = Get-Content -Raw -Encoding UTF8 $UserLocks
      if ($LocksRaw -notmatch '"human:Haaper"') {
        $PreservedSoulLocks = Join-Path $TmpDir "soul-locks.user.json"
        Copy-Item -Force $UserLocks $PreservedSoulLocks
      }
    }
    Write-Log "已备份旧系统托管区至 $BackupPath"
  } else {
    New-Item -ItemType Directory -Path $TargetDir -Force | Out-Null
  }

  # 同步系统托管区（保护用户 data.json 与个人笔记）
  foreach ($Rel in @("System\organs", "System\contracts", "System\guides", "System\computations", "System\schedules", "bin")) {
    $SrcItem = Join-Path $SrcRoot $Rel
    if (Test-Path $SrcItem) {
      $DstItem = Join-Path $TargetDir $Rel
      if (Test-Path $DstItem) { Remove-Item -Recurse -Force $DstItem }
      New-Item -ItemType Directory -Path (Split-Path $DstItem -Parent) -Force | Out-Null
      Copy-Item -Recurse -Force $SrcItem $DstItem
    }
  }
  if ($PreservedSoulLocks -and (Test-Path $PreservedSoulLocks)) {
    Copy-Item -Force $PreservedSoulLocks (Join-Path $TargetDir "System\contracts\soul-locks.json")
  }

  # 同步预编译插件与 Obsidian 预设（升级时保护 data.json 与已有配置）
  $PluginDst = Join-Path $TargetDir ".obsidian\plugins\talos-brain"
  New-Item -ItemType Directory -Path $PluginDst -Force | Out-Null
  foreach ($F in @("manifest.json", "main.js", "styles.css")) {
    $SrcF = Join-Path $SrcRoot ".obsidian\plugins\talos-brain\$F"
    if (Test-Path $SrcF) { Copy-Item -Force $SrcF (Join-Path $PluginDst $F) }
  }
  $DataJsonDst = Join-Path $PluginDst "data.json"
  $DataJsonSrc = Join-Path $SrcRoot ".obsidian\plugins\talos-brain\data.json"
  if ((-not (Test-Path $DataJsonDst)) -and (Test-Path $DataJsonSrc)) {
    Copy-Item -Force $DataJsonSrc $DataJsonDst
  }
  foreach ($Cfg in @("community-plugins.json", "graph.json", "core-plugins.json", "app.json", "appearance.json")) {
    $CfgDst = Join-Path $TargetDir ".obsidian\$Cfg"
    $CfgSrc = Join-Path $SrcRoot ".obsidian\$Cfg"
    if ((-not (Test-Path $CfgDst)) -and (Test-Path $CfgSrc)) {
      Copy-Item -Force $CfgSrc $CfgDst
    }
  }

  # 用户数据区、身份/灵魂脚手架与跨 Agent 适配层
  if (-not $IsUpgrade) {
    foreach ($D in @("00-收件箱", "01-日志", "02-洞察", "03-素材", "04-项目", "05-归档", "06-输出", "07-模板", "System\Identity", "System\灵魂", ".claude", ".cursor", ".agents")) {
      $SrcD = Join-Path $SrcRoot $D
      $DstD = Join-Path $TargetDir $D
      if (Test-Path $SrcD) {
        New-Item -ItemType Directory -Path (Split-Path $DstD -Parent) -Force | Out-Null
        Copy-Item -Recurse -Force $SrcD $DstD
      } else {
        New-Item -ItemType Directory -Path $DstD -Force | Out-Null
      }
    }
    foreach ($Doc in @("README.md", "AGENTS.md", "PROMPTS.md", "pyproject.toml", ".gitignore", ".mcp.json")) {
      $SrcDoc = Join-Path $SrcRoot $Doc
      $DstDoc = Join-Path $TargetDir $Doc
      if ((Test-Path $SrcDoc) -and (-not (Test-Path $DstDoc))) { Copy-Item -Force $SrcDoc $DstDoc }
    }
    $SysReadmeSrc = Join-Path $SrcRoot "System\_README.md"
    if (Test-Path $SysReadmeSrc) { Copy-Item -Force $SysReadmeSrc (Join-Path $TargetDir "System\_README.md") }
  } else {
    foreach ($D in @("System\灵魂", ".claude", ".cursor", ".agents")) {
      $SrcD = Join-Path $SrcRoot $D
      $DstD = Join-Path $TargetDir $D
      if ((-not (Test-Path $DstD)) -and (Test-Path $SrcD)) {
        New-Item -ItemType Directory -Path (Split-Path $DstD -Parent) -Force | Out-Null
        Copy-Item -Recurse -Force $SrcD $DstD
      }
    }
    foreach ($Doc in @("README.md", "pyproject.toml", ".gitignore", ".mcp.json")) {
      $SrcDoc = Join-Path $SrcRoot $Doc
      $DstDoc = Join-Path $TargetDir $Doc
      if ((Test-Path $SrcDoc) -and (-not (Test-Path $DstDoc))) { Copy-Item -Force $SrcDoc $DstDoc }
    }
  }

  # 检测 Python 3.11+ 并在 Full 模式执行本地适配层编译、MCP 配置与体检
  $EngineMode = "lite"
  $PythonExe = ""
  foreach ($PyCmd in @((Join-Path $TargetDir ".venv\Scripts\python.exe"), "py", "python", "python3")) {
    $Found = Get-Command $PyCmd -ErrorAction SilentlyContinue
    if ($Found) {
      try {
        $ArgsPy = if ($PyCmd -eq "py") {
          @("-3", "-c", "import sys; print(sys.executable) if sys.version_info >= (3, 11) else sys.exit(1)")
        } else {
          @("-c", "import sys; print(sys.executable) if sys.version_info >= (3, 11) else sys.exit(1)")
        }
        $OutPy = & $Found.Source @ArgsPy 2>$null
        if ($LASTEXITCODE -eq 0 -and $OutPy) {
          $EngineMode = "full"
          $PythonExe = ($OutPy | Select-Object -First 1).Trim()
          break
        }
      } catch {}
    }
  }

  $AdaptersCompiled = $false
  $DoctorScore = $null
  if ($EngineMode -eq "full" -and $PythonExe) {
    $env:PYTHONUTF8 = "1"
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $CliEntry = Join-Path $TargetDir "bin\talos-brain"
    try {
      & $PythonExe -B $CliEntry --repo $TargetDir compile-adapters *> $null
      if ($LASTEXITCODE -eq 0) { $AdaptersCompiled = $true }
    } catch {}

    $McpPath = Join-Path $TargetDir ".mcp.json"
    $ShouldWriteMcp = (-not (Test-Path $McpPath)) -or ((Get-Content -Raw -Encoding UTF8 $McpPath) -match '"talos-brain"')
    if ($ShouldWriteMcp) {
      @{
        mcpServers = @{
          "talos-brain" = @{
            command = $PythonExe
            args = @("-B", $CliEntry, "mcp")
          }
        }
      } | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 $McpPath
    }

    try {
      $DocRaw = & $PythonExe -B $CliEntry --repo $TargetDir doctor 2>$null
      if ($LASTEXITCODE -eq 0 -and $DocRaw) {
        $DocObj = $DocRaw | ConvertFrom-Json
        $DoctorScore = $DocObj.diagnostic.score
      }
    } catch {}
  }

  $TalosDir = Join-Path $TargetDir ".talos"
  New-Item -ItemType Directory -Path $TalosDir -Force | Out-Null
  @{
    bundle_version = $ResolvedVersion
    engine_mode = $EngineMode
    adapters_compiled = $AdaptersCompiled
    installed_at = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ss")
  } | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $TalosDir "manifest.json")

  if ($Json) {
    @{
      ok = $true
      vault_path = $TargetDir
      version = $ResolvedVersion
      is_upgrade = $IsUpgrade
      engine_mode = $EngineMode
      adapters_compiled = $AdaptersCompiled
      doctor_score = $DoctorScore
    } | ConvertTo-Json -Compress
  } else {
    Write-Log "完成！外脑目录：$TargetDir（版本：$ResolvedVersion，模式：$EngineMode，体检分：$DoctorScore）"
    Write-Log "下一步："
    Write-Log "  1. 打开 Obsidian → 打开本地仓库 → 选择 $TargetDir 并启用 TalosBrain 插件（可选安装社区插件 Claudian）。"
    Write-Log "  2. 用 Claude Code / Cursor / Antigravity / Codex 打开 $TargetDir，10 大命令、Hooks 与本地 MCP 已自动就绪。"
    Write-Log "  3. 如需开启每日 10:00 心跳晨报与凌晨 03:30 夜间做梦：powershell -ExecutionPolicy Bypass -File `"$TargetDir\System\schedules\windows\register-tasks.ps1`""
  }
} finally {
  if (Test-Path $TmpDir) { Remove-Item -Recurse -Force $TmpDir }
}
