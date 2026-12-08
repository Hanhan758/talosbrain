<#
.SYNOPSIS
  TalosBrain Windows PowerShell 一行安装与原地无损升级脚本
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
    $Rel = Invoke-RestMethod -Uri $ApiUrl -Headers @{ "User-Agent" = "talosbrain-installer/1.0" }
    $ResolvedVersion = $Rel.tag_name
    $ZipAsset = $Rel.assets | Where-Object { $_.name -match '^talosbrain-bundle-.*\.zip$' } | Select-Object -First 1
    $ShaAsset = $Rel.assets | Where-Object { $_.name -eq 'SHA256SUMS.txt' } | Select-Object -First 1
    if (-not $ZipAsset) { Fail-Out "未在 Release ($ResolvedVersion) 中找到 .zip 部署包" }

    $ArchivePath = Join-Path $TmpDir $ZipAsset.name
    Write-Log "正在下载 $($ZipAsset.name)..."
    Invoke-WebRequest -Uri $ZipAsset.browser_download_url -OutFile $ArchivePath

    if ($ShaAsset) {
      $ShaPath = Join-Path $TmpDir "SHA256SUMS.txt"
      Invoke-WebRequest -Uri $ShaAsset.browser_download_url -OutFile $ShaPath
      $MatchLine = Get-Content $ShaPath | Where-Object { $_ -match [regex]::Escape($ZipAsset.name) } | Select-Object -First 1
      if ($MatchLine) {
        $Expected = ($MatchLine.Trim() -split '\s+')[0].ToLower()
        $Actual = (Get-FileHash -Algorithm SHA256 $ArchivePath).Hash.ToLower()
        if ($Actual -ne $Expected) { Fail-Out "SHA256 校验失败，文件可能已损坏" }
        Write-Log "SHA256 校验通过"
      }
    }
  }

  $ExtractDir = Join-Path $TmpDir "extracted"
  Expand-Archive -Path $ArchivePath -DestinationPath $ExtractDir -Force
  $FirstDir = Get-ChildItem -Directory $ExtractDir | Select-Object -First 1
  $SrcRoot = if ($FirstDir) { $FirstDir.FullName } else { $ExtractDir }

  if ($IsUpgrade) {
    $Ts = Get-Date -Format "yyyyMMdd-HHmmss"
    $BackupPath = Join-Path $TargetDir ".talos\backups\$Ts"
    New-Item -ItemType Directory -Path $BackupPath -Force | Out-Null
    foreach ($Rel in @(".obsidian\plugins\talos-brain", "System\organs", "System\contracts", "System\guides", "System\computations", "bin")) {
      $SrcCur = Join-Path $TargetDir $Rel
      if (Test-Path $SrcCur) {
        $DstCur = Join-Path $BackupPath $Rel
        New-Item -ItemType Directory -Path (Split-Path $DstCur -Parent) -Force | Out-Null
        Copy-Item -Recurse -Force $SrcCur $DstCur
      }
    }
    Write-Log "已备份旧系统托管区至 $BackupPath"
  } else {
    New-Item -ItemType Directory -Path $TargetDir -Force | Out-Null
  }

  # 同步系统托管区（保护用户 data.json）
  foreach ($Rel in @("System\organs", "System\contracts", "System\guides", "System\computations", "bin")) {
    $SrcItem = Join-Path $SrcRoot $Rel
    if (Test-Path $SrcItem) {
      $DstItem = Join-Path $TargetDir $Rel
      if (Test-Path $DstItem) { Remove-Item -Recurse -Force $DstItem }
      New-Item -ItemType Directory -Path (Split-Path $DstItem -Parent) -Force | Out-Null
      Copy-Item -Recurse -Force $SrcItem $DstItem
    }
  }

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
  $CommDst = Join-Path $TargetDir ".obsidian\community-plugins.json"
  $CommSrc = Join-Path $SrcRoot ".obsidian\community-plugins.json"
  if ((-not (Test-Path $CommDst)) -and (Test-Path $CommSrc)) {
    Copy-Item -Force $CommSrc $CommDst
  }

  # 仅首次建库写入用户数据区
  if (-not $IsUpgrade) {
    foreach ($D in @("00-收件箱", "01-日志", "02-洞察", "03-素材", "04-项目", "05-归档", "06-输出", "07-模板", "System\Identity")) {
      $SrcD = Join-Path $SrcRoot $D
      $DstD = Join-Path $TargetDir $D
      if (Test-Path $SrcD) {
        New-Item -ItemType Directory -Path (Split-Path $DstD -Parent) -Force | Out-Null
        Copy-Item -Recurse -Force $SrcD $DstD
      } else {
        New-Item -ItemType Directory -Path $DstD -Force | Out-Null
      }
    }
    foreach ($Doc in @("AGENTS.md", "PROMPTS.md", "pyproject.toml", ".gitignore")) {
      $SrcDoc = Join-Path $SrcRoot $Doc
      $DstDoc = Join-Path $TargetDir $Doc
      if ((Test-Path $SrcDoc) -and (-not (Test-Path $DstDoc))) { Copy-Item -Force $SrcDoc $DstDoc }
    }
    $SysReadmeSrc = Join-Path $SrcRoot "System\_README.md"
    if (Test-Path $SysReadmeSrc) { Copy-Item -Force $SysReadmeSrc (Join-Path $TargetDir "System\_README.md") }
  }

  # 检测 Python 3.11+
  $EngineMode = "lite"
  foreach ($PyCmd in @("py", "python", "python3")) {
    if (Get-Command $PyCmd -ErrorAction SilentlyContinue) {
      try {
        $ArgsPy = if ($PyCmd -eq "py") { @("-3", "-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)") } else { @("-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)") }
        & $PyCmd @ArgsPy 2>$null
        if ($LASTEXITCODE -eq 0) { $EngineMode = "full"; break }
      } catch {}
    }
  }

  $TalosDir = Join-Path $TargetDir ".talos"
  New-Item -ItemType Directory -Path $TalosDir -Force | Out-Null
  @{
    bundle_version = $ResolvedVersion
    engine_mode = $EngineMode
    installed_at = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ss")
  } | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $TalosDir "manifest.json")

  if ($Json) {
    @{ ok = $true; vault_path = $TargetDir; version = $ResolvedVersion; is_upgrade = $IsUpgrade; engine_mode = $EngineMode } | ConvertTo-Json -Compress
  } else {
    Write-Log "完成！外脑目录：$TargetDir（版本：$ResolvedVersion，模式：$EngineMode）"
    Write-Log "下一步：打开 Obsidian → 打开本地仓库 → 选择 $TargetDir 并启用 TalosBrain 插件。"
  }
} finally {
  if (Test-Path $TmpDir) { Remove-Item -Recurse -Force $TmpDir }
}
