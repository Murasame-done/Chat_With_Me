param(
  [ValidateSet('setup', 'start', 'setup-and-start', 'status', 'stop-local', 'stop-remote', 'prepare-rtc', 'tail-logs', 'install-frontend')]
  [string]$Action = 'start',
  [string]$AvatarId
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Get-BundleRoot {
  return (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
}

function Get-BundleConfigPath {
  return (Join-Path (Get-BundleRoot) 'bundle-config.local.json')
}

function Get-BundleRepoRoot {
  return (Resolve-Path (Join-Path (Get-BundleRoot) '..')).Path
}

function Get-RepoScriptPath {
  param(
    [Parameter(Mandatory = $true)]
    [string]$RelativePath
  )

  $path = Join-Path (Get-BundleRepoRoot) $RelativePath
  if (-not (Test-Path $path)) {
    throw "Required repo path not found: $path"
  }
  return $path
}

function ConvertTo-Hashtable {
  param(
    [Parameter(Mandatory = $true)]
    [object]$InputObject
  )

  $result = @{}
  foreach ($property in $InputObject.PSObject.Properties) {
    $value = $property.Value
    if ($null -eq $value) {
      $result[$property.Name] = $null
    } elseif ($value -is [pscustomobject]) {
      $result[$property.Name] = ConvertTo-Hashtable -InputObject $value
    } else {
      $result[$property.Name] = $value
    }
  }
  return $result
}

function Parse-SshCommand {
  param(
    [Parameter(Mandatory = $true)]
    [string]$SshCommand
  )

  $trimmed = $SshCommand.Trim()
  if ($trimmed -notmatch '(^|\s)ssh(\.exe)?(\s|$)') {
    throw "Invalid SSH command: $trimmed"
  }

  $port = 22
  if ($trimmed -match '(^|\s)-p\s+(?<port>\d+)(\s|$)') {
    $port = [int]$Matches.port
  }

  if ($trimmed -notmatch '(?<user>[^@\s]+)@(?<host>[^\s]+)$') {
    throw "Cannot parse SSH target from command: $trimmed"
  }

  return @{
    ssh_command = $trimmed
    ssh_user = $Matches.user
    ssh_host = $Matches.host
    ssh_port = $port
  }
}

function Save-BundleConfig {
  param(
    [Parameter(Mandatory = $true)]
    [hashtable]$Config
  )

  $path = Get-BundleConfigPath
  $Config | ConvertTo-Json -Depth 10 | Set-Content -Path $path -Encoding UTF8
  return $path
}

function Load-BundleConfig {
  $path = Get-BundleConfigPath
  if (-not (Test-Path $path)) {
    return $null
  }

  $raw = Get-Content -Raw $path
  if ([string]::IsNullOrWhiteSpace($raw)) {
    return $null
  }

  return ConvertTo-Hashtable -InputObject ($raw | ConvertFrom-Json)
}

function Prompt-BundleConfig {
  Write-Host ''
  Write-Host '首次配置 OpenAvatar SSH 联调包' -ForegroundColor Cyan
  Write-Host '请按提示输入 SSH 命令和密码。' -ForegroundColor DarkGray
  Write-Host ''

  $sshCommand = Read-Host 'SSH 命令（例如 ssh -p 49247 root@connect.westd.seetacloud.com）'
  if ([string]::IsNullOrWhiteSpace($sshCommand)) {
    throw 'SSH command is required.'
  }

  $sshPassword = Read-Host 'SSH 密码'
  if ([string]::IsNullOrWhiteSpace($sshPassword)) {
    throw 'SSH password is required.'
  }

  $parsed = Parse-SshCommand -SshCommand $sshCommand

  return @{
    ssh_command = $parsed.ssh_command
    ssh_user = $parsed.ssh_user
    ssh_host = $parsed.ssh_host
    ssh_port = $parsed.ssh_port
    ssh_password = $sshPassword
    remote_chat_root = '/root/autodl-tmp/chat'
    default_avatar_id = '95c49c62-cfd9-4dd7-a4e6-a23a52a508ba'
  }
}

function Ensure-BundleConfig {
  param(
    [switch]$Force
  )

  $config = if ($Force) { $null } else { Load-BundleConfig }
  if ($null -ne $config) {
    return $config
  }

  $config = Prompt-BundleConfig
  $path = Save-BundleConfig -Config $config
  Write-Host ''
  Write-Host "配置已保存到: $path" -ForegroundColor Green
  return $config
}

function Set-BundleEnvironment {
  param(
    [Parameter(Mandatory = $true)]
    [hashtable]$Config
  )

  $env:OPENAVATAR_SSH_USER = [string]$Config.ssh_user
  $env:OPENAVATAR_SSH_HOST = [string]$Config.ssh_host
  $env:OPENAVATAR_SSH_PORT = [string]$Config.ssh_port
  $env:OPENAVATAR_SSH_PASSWORD = [string]$Config.ssh_password

  if ($Config.ContainsKey('remote_chat_root') -and -not [string]::IsNullOrWhiteSpace([string]$Config.remote_chat_root)) {
    $env:OPENAVATAR_REMOTE_CHAT_ROOT = [string]$Config.remote_chat_root
  }

  if ($Config.ContainsKey('default_avatar_id') -and -not [string]::IsNullOrWhiteSpace([string]$Config.default_avatar_id)) {
    $env:OPENAVATAR_DEFAULT_AVATAR_ID = [string]$Config.default_avatar_id
  }
}

function Invoke-RepoFile {
  param(
    [Parameter(Mandatory = $true)]
    [string]$RelativePath,
    [string[]]$Arguments = @()
  )

  $scriptPath = Get-RepoScriptPath -RelativePath $RelativePath
  & $scriptPath @Arguments
}

function Start-DebugBundle {
  param(
    [Parameter(Mandatory = $true)]
    [hashtable]$Config
  )

  Set-BundleEnvironment -Config $Config
  Invoke-RepoFile -RelativePath 'ops\local\start-local-debug.ps1' -Arguments @(
    '-SshPassword', [string]$Config.ssh_password,
    '-SyncRemoteOps',
    '-RestartRemote'
  )

  Write-Host ''
  Write-Host '联调已启动。' -ForegroundColor Green
  Write-Host 'Frontend:   http://127.0.0.1:5173/#/avatars'
  Write-Host 'Management: http://127.0.0.1:18000/health'
  Write-Host 'RAG:        http://127.0.0.1:19000/api/v1/health/ready'
  Write-Host 'RTC:        http://127.0.0.1:8282/openavatarchat/initconfig'
}

function Show-DebugBundleStatus {
  param(
    [Parameter(Mandatory = $true)]
    [hashtable]$Config
  )

  Set-BundleEnvironment -Config $Config
  Invoke-RepoFile -RelativePath 'ops\local\status.ps1' -Arguments @(
    '-SshPassword', [string]$Config.ssh_password
  )
}

function Stop-DebugBundleLocal {
  Invoke-RepoFile -RelativePath 'ops\local\stop-local-debug.ps1'
  Write-Host ''
  Write-Host '本地前端和 SSH 隧道已停止。' -ForegroundColor Green
}

function Stop-DebugBundleRemote {
  param(
    [Parameter(Mandatory = $true)]
    [hashtable]$Config
  )

  Set-BundleEnvironment -Config $Config
  Invoke-RepoFile -RelativePath 'ops\local\stop-remote.ps1' -Arguments @(
    '-SshPassword', [string]$Config.ssh_password
  )
}

function Prepare-DebugBundleAvatarRtc {
  param(
    [Parameter(Mandatory = $true)]
    [hashtable]$Config,
    [string]$AvatarId
  )

  $resolvedAvatarId = if ([string]::IsNullOrWhiteSpace($AvatarId)) {
    Read-Host '请输入 avatar_id'
  } else {
    $AvatarId
  }

  if ([string]::IsNullOrWhiteSpace($resolvedAvatarId)) {
    throw 'AvatarId is required.'
  }

  Set-BundleEnvironment -Config $Config
  Invoke-RepoFile -RelativePath 'ops\local\prepare-avatar-rtc.ps1' -Arguments @(
    '-AvatarId', $resolvedAvatarId
  )
}

function Tail-DebugBundleRemoteLogs {
  param(
    [Parameter(Mandatory = $true)]
    [hashtable]$Config
  )

  Set-BundleEnvironment -Config $Config
  Invoke-RepoFile -RelativePath 'ops\local\tail-remote-logs.ps1' -Arguments @(
    '-SshPassword', [string]$Config.ssh_password,
    '-Lines', '120'
  )
}

function Install-DebugBundleFrontendDeps {
  $frontendDir = Get-RepoScriptPath -RelativePath 'ChatAvatar\src\handlers\client\rtc_client\frontend'
  Push-Location $frontendDir
  try {
    & npm.cmd install
  } finally {
    Pop-Location
  }
}

$bundleConfig = switch ($Action) {
  'setup' { Ensure-BundleConfig -Force; break }
  'start' { Ensure-BundleConfig; break }
  'setup-and-start' { Ensure-BundleConfig -Force; break }
  'status' { Ensure-BundleConfig; break }
  'stop-local' { $null; break }
  'stop-remote' { Ensure-BundleConfig; break }
  'prepare-rtc' { Ensure-BundleConfig; break }
  'tail-logs' { Ensure-BundleConfig; break }
  'install-frontend' { $null; break }
}

switch ($Action) {
  'setup' {
    Write-Host ''
    Write-Host '配置完成。后续直接双击 01_start_debug.bat 即可。' -ForegroundColor Green
  }
  'start' {
    Start-DebugBundle -Config $bundleConfig
  }
  'setup-and-start' {
    Start-DebugBundle -Config $bundleConfig
  }
  'status' {
    Show-DebugBundleStatus -Config $bundleConfig
  }
  'stop-local' {
    Stop-DebugBundleLocal
  }
  'stop-remote' {
    Stop-DebugBundleRemote -Config $bundleConfig
  }
  'prepare-rtc' {
    Prepare-DebugBundleAvatarRtc -Config $bundleConfig -AvatarId $AvatarId
  }
  'tail-logs' {
    Tail-DebugBundleRemoteLogs -Config $bundleConfig
  }
  'install-frontend' {
    Install-DebugBundleFrontendDeps
  }
}
