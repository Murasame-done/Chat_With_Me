Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

. (Join-Path $PSScriptRoot 'common.ps1')

function Get-CodeSnapshotConfig {
  param(
    [string]$RepoRoot = (Get-OpenAvatarRepoRoot)
  )

  $entries = @(
    @{ type = 'directory'; relative_path = 'ChatAvatar\backend' },
    @{ type = 'directory'; relative_path = 'ChatAvatar\config' },
    @{ type = 'directory'; relative_path = 'ChatAvatar\scripts' },
    @{ type = 'directory'; relative_path = 'ChatAvatar\src' },
    @{ type = 'directory'; relative_path = 'OpenAvatarChat\backend' },
    @{ type = 'directory'; relative_path = 'OpenAvatarChat\config' },
    @{ type = 'directory'; relative_path = 'OpenAvatarChat\scripts' },
    @{ type = 'directory'; relative_path = 'OpenAvatarChat\src' },
    @{ type = 'directory'; relative_path = 'ops' },
    @{ type = 'directory'; relative_path = 'raw\OpenAvatarChat\src\handlers\client\rtc_client' },
    @{ type = 'directory'; relative_path = 'raw\OpenAvatarChat\src\service\rtc_service' },
    @{ type = 'file'; relative_path = '已完成.md' },
    @{ type = 'file'; relative_path = '前端重构-用户工作台方案.md' }
  )

  $excludeDirNames = @(
    '.git',
    '.git_snapshots',
    '.rollback',
    'node_modules',
    'dist',
    '__pycache__',
    '.pytest_cache',
    '.mypy_cache',
    '.ruff_cache',
    '.vite',
    '.idea',
    '.vs',
    '.codex_tmp',
    '.conda_env',
    'coturn-data',
    'runtime',
    'weights',
    'LAM_Audio2Expression',
    'MuseTalk',
    'CosyVoice',
    'MiniCPM-o',
    'silero_vad',
    'gradio_webrtc_videochat'
  )

  return @{
    RepoRoot = $RepoRoot
    SnapshotRepoRoot = (Join-Path $RepoRoot '.snap')
    SnapshotDataRoot = (Join-Path $RepoRoot '.snap\s')
    Entries = $entries
    ExcludeDirNames = $excludeDirNames
  }
}

function Ensure-CodeSnapshotRepo {
  param(
    [hashtable]$Config
  )

  if (-not (Test-Path $Config.SnapshotRepoRoot)) {
    New-Item -ItemType Directory -Force -Path $Config.SnapshotRepoRoot | Out-Null
  }
  if (-not (Test-Path $Config.SnapshotDataRoot)) {
    New-Item -ItemType Directory -Force -Path $Config.SnapshotDataRoot | Out-Null
  }
  if (-not (Test-Path (Join-Path $Config.SnapshotRepoRoot '.git'))) {
    git -C $Config.SnapshotRepoRoot init | Out-Null
  }
  git -C $Config.SnapshotRepoRoot config core.longpaths true | Out-Null

  $userName = git -C $Config.SnapshotRepoRoot config --get user.name
  if ([string]::IsNullOrWhiteSpace($userName)) {
    git -C $Config.SnapshotRepoRoot config user.name 'Codex Snapshot' | Out-Null
  }
  $userEmail = git -C $Config.SnapshotRepoRoot config --get user.email
  if ([string]::IsNullOrWhiteSpace($userEmail)) {
    git -C $Config.SnapshotRepoRoot config user.email 'codex-snapshot@local' | Out-Null
  }
}

function New-CodeSnapshotId {
  param(
    [string]$Label
  )

  $timestamp = Get-Date -Format 'yyyyMMdd_HHmmss'
  $trimmedLabel = ($Label ?? '').Trim()
  if ([string]::IsNullOrWhiteSpace($trimmedLabel)) {
    return $timestamp
  }
  $safeLabel = ($trimmedLabel -replace '[^0-9A-Za-z\u4e00-\u9fff_-]+', '_').Trim('_')
  if ([string]::IsNullOrWhiteSpace($safeLabel)) {
    return $timestamp
  }
  return "$timestamp`_$safeLabel"
}

function Invoke-CodeSnapshotRobocopy {
  param(
    [Parameter(Mandatory = $true)]
    [string]$Source,
    [Parameter(Mandatory = $true)]
    [string]$Destination,
    [Parameter(Mandatory = $true)]
    [string[]]$ExcludeDirNames,
    [switch]$Mirror
  )

  if (-not (Test-Path $Source)) {
    return
  }

  if (-not (Test-Path $Destination)) {
    New-Item -ItemType Directory -Force -Path $Destination | Out-Null
  }

  $args = @(
    $Source,
    $Destination,
    '/R:1',
    '/W:1',
    '/XJ',
    '/NFL',
    '/NDL',
    '/NJH',
    '/NJS',
    '/NP'
  )

  if ($Mirror) {
    $args += '/MIR'
  } else {
    $args += '/E'
  }

  if ($ExcludeDirNames.Count -gt 0) {
    $args += '/XD'
    $args += $ExcludeDirNames
  }

  & robocopy @args | Out-Null
  if ($LASTEXITCODE -ge 8) {
    throw "robocopy failed: source=$Source destination=$Destination exit_code=$LASTEXITCODE"
  }
}

function Test-CodeSnapshotPathInsideRepo {
  param(
    [Parameter(Mandatory = $true)]
    [string]$RepoRoot,
    [Parameter(Mandatory = $true)]
    [string]$Path
  )

  $resolvedRepoRoot = [System.IO.Path]::GetFullPath($RepoRoot)
  $resolvedPath = [System.IO.Path]::GetFullPath($Path)
  return $resolvedPath.StartsWith($resolvedRepoRoot, [System.StringComparison]::OrdinalIgnoreCase)
}
