Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-OpenAvatarRepoRoot {
  return (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
}

function Get-OpenAvatarOpsConfig {
  param(
    [string]$RepoRoot = (Get-OpenAvatarRepoRoot)
  )

  $sshUser = if ($env:OPENAVATAR_SSH_USER) { $env:OPENAVATAR_SSH_USER } else { 'root' }
  $sshHost = if ($env:OPENAVATAR_SSH_HOST) { $env:OPENAVATAR_SSH_HOST } else { 'connect.westd.seetacloud.com' }
  $sshPort = if ($env:OPENAVATAR_SSH_PORT) { [int]$env:OPENAVATAR_SSH_PORT } else { 49247 }
  $remoteChatRoot = if ($env:OPENAVATAR_REMOTE_CHAT_ROOT) { $env:OPENAVATAR_REMOTE_CHAT_ROOT } else { '/root/autodl-tmp/chat' }
  $defaultAvatarId = if ($env:OPENAVATAR_DEFAULT_AVATAR_ID) { $env:OPENAVATAR_DEFAULT_AVATAR_ID } else { '95c49c62-cfd9-4dd7-a4e6-a23a52a508ba' }

  $askPassCandidates = @(
    (Join-Path $RepoRoot 'ops\local\ssh_askpass.cmd'),
    (Join-Path $RepoRoot '._server_sync\ssh_askpass.cmd'),
    (Join-Path $RepoRoot '_server_sync\ssh_askpass.cmd')
  )
  $askPassPath = $askPassCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
  if (-not $askPassPath) {
    throw "SSH askpass script not found. Tried: $($askPassCandidates -join ', ')"
  }

  $runtimeDir = Join-Path $RepoRoot 'ops\runtime'
  $frontendDir = Join-Path $RepoRoot 'ChatAvatar\src\handlers\client\rtc_client\frontend'
  $viteCmd = Join-Path $frontendDir 'node_modules\.bin\vite.cmd'

  return @{
    RepoRoot = $RepoRoot
    OpsRoot = (Join-Path $RepoRoot 'ops')
    RuntimeDir = $runtimeDir
    AskPassPath = $askPassPath
    FrontendDir = $frontendDir
    FrontendViteCmd = $viteCmd
    SshUser = $sshUser
    SshHost = $sshHost
    SshPort = $sshPort
    SshTarget = "$sshUser@$sshHost"
    RemoteChatRoot = $remoteChatRoot
    RemoteOpsRoot = "$remoteChatRoot/ops"
    RemoteOpsScriptsRoot = "$remoteChatRoot/ops/remote"
    RemoteStatusScript = "$remoteChatRoot/ops/remote/status.sh"
    RemoteRestartScript = "$remoteChatRoot/ops/remote/restart-services.sh"
    RemoteStopScript = "$remoteChatRoot/ops/remote/stop-services.sh"
    RemoteStartRtcScript = "$remoteChatRoot/ops/remote/start-rtc.sh"
    RemoteSetupLamExportScript = "$remoteChatRoot/ops/remote/setup-lam-export.sh"
    RemoteOrganizeScript = "$remoteChatRoot/ops/remote/organize-root.sh"
    RemoteTailLogsScript = "$remoteChatRoot/ops/remote/tail-logs.sh"
    LocalPorts = @{
      Frontend = 5173
      Management = 18000
      Rag = 19000
      RTC = 8282
      Turn = 3478
    }
    DefaultAvatarId = $defaultAvatarId
  }
}

function Ensure-OpenAvatarRuntimeDir {
  param(
    [hashtable]$Config
  )

  if (-not (Test-Path $Config.RuntimeDir)) {
    New-Item -ItemType Directory -Force -Path $Config.RuntimeDir | Out-Null
  }
}

function Get-OpenAvatarSshPassword {
  param(
    [string]$SshPassword
  )

  if (-not [string]::IsNullOrWhiteSpace($SshPassword)) {
    return $SshPassword
  }
  if (-not [string]::IsNullOrWhiteSpace($env:OPENAVATAR_SSH_PASSWORD)) {
    return $env:OPENAVATAR_SSH_PASSWORD
  }
  if (-not [string]::IsNullOrWhiteSpace($env:CHATAVATAR_SSH_PASSWORD)) {
    return $env:CHATAVATAR_SSH_PASSWORD
  }
  throw 'Missing SSH password. Pass -SshPassword or set OPENAVATAR_SSH_PASSWORD.'
}

function Set-OpenAvatarSshEnvironment {
  param(
    [string]$SshPassword,
    [hashtable]$Config
  )

  $resolvedPassword = Get-OpenAvatarSshPassword -SshPassword $SshPassword
  $env:SSH_PASSWORD = $resolvedPassword
  $env:SSH_ASKPASS = $Config.AskPassPath
  $env:SSH_ASKPASS_REQUIRE = 'force'
  $env:DISPLAY = '1'
  return $resolvedPassword
}

function ConvertTo-BashSingleQuoted {
  param(
    [Parameter(Mandatory = $true)]
    [string]$Value
  )

  return "'{0}'" -f ($Value.Replace("'", "'""'""'"))
}

function Invoke-OpenAvatarRemoteScript {
  param(
    [hashtable]$Config,
    [string]$SshPassword,
    [Parameter(Mandatory = $true)]
    [string]$RemoteScript,
    [string[]]$Arguments = @()
  )

  Set-OpenAvatarSshEnvironment -SshPassword $SshPassword -Config $Config | Out-Null
  $quotedArgs = @($Arguments | ForEach-Object { ConvertTo-BashSingleQuoted -Value $_ }) -join ' '
  $remoteCommand = if ([string]::IsNullOrWhiteSpace($quotedArgs)) {
    "bash $(ConvertTo-BashSingleQuoted -Value $RemoteScript)"
  } else {
    "bash $(ConvertTo-BashSingleQuoted -Value $RemoteScript) $quotedArgs"
  }

  & ssh.exe '-o' 'StrictHostKeyChecking=no' '-p' "$($Config.SshPort)" $Config.SshTarget $remoteCommand
}

function Test-OpenAvatarListeningPort {
  param(
    [Parameter(Mandatory = $true)]
    [int]$Port
  )

  $output = cmd /c "netstat -ano | findstr :$Port"
  return [bool]($output | Select-String 'LISTENING' | Select-Object -First 1)
}

function Start-OpenAvatarBackgroundProcess {
  param(
    [Parameter(Mandatory = $true)]
    [string]$FilePath,
    [Parameter(Mandatory = $true)]
    [string[]]$ArgumentList,
    [Parameter(Mandatory = $true)]
    [string]$WorkingDirectory,
    [Parameter(Mandatory = $true)]
    [string]$StdoutPath,
    [Parameter(Mandatory = $true)]
    [string]$StderrPath
  )

  if (Test-Path $StdoutPath) { Remove-Item $StdoutPath -Force }
  if (Test-Path $StderrPath) { Remove-Item $StderrPath -Force }

  Start-Process `
    -FilePath $FilePath `
    -ArgumentList $ArgumentList `
    -WorkingDirectory $WorkingDirectory `
    -RedirectStandardOutput $StdoutPath `
    -RedirectStandardError $StderrPath `
    -WindowStyle Hidden | Out-Null
}

function Get-OpenAvatarListeningProcessIds {
  param(
    [Parameter(Mandatory = $true)]
    [int]$Port
  )

  $output = cmd /c "netstat -ano -p tcp | findstr LISTENING | findstr :$Port"
  $processIds = New-Object System.Collections.Generic.List[int]
  foreach ($line in $output) {
    $parts = ($line -split '\s+') | Where-Object { $_ }
    if ($parts.Count -lt 5) {
      continue
    }
    $localAddress = $parts[1]
    if ($localAddress -notmatch "[:\.]$Port$") {
      continue
    }
    $rawPid = $parts[-1]
    $parsedPid = 0
    if ([int]::TryParse($rawPid, [ref]$parsedPid) -and $parsedPid -gt 0) {
      $processIds.Add($parsedPid)
    }
  }
  return @($processIds | Sort-Object -Unique)
}

function Stop-OpenAvatarPortOwners {
  param(
    [Parameter(Mandatory = $true)]
    [int[]]$Ports
  )

  $processIds = foreach ($port in $Ports) {
    Get-OpenAvatarListeningProcessIds -Port $port
  }

  $stoppedIds = New-Object System.Collections.Generic.List[int]
  foreach ($processId in ($processIds | Where-Object { $_ -gt 0 } | Sort-Object -Unique)) {
    try {
      Stop-Process -Id $processId -Force -ErrorAction Stop
      $stoppedIds.Add($processId)
    } catch {
      continue
    }
  }

  return @($stoppedIds | Sort-Object -Unique)
}

function Wait-OpenAvatarHttp {
  param(
    [Parameter(Mandatory = $true)]
    [string]$Url,
    [int]$TimeoutSeconds = 40
  )

  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  $lastError = $null
  while ((Get-Date) -lt $deadline) {
    try {
      Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 5 | Out-Null
      return
    } catch {
      $lastError = $_
      Start-Sleep -Milliseconds 500
    }
  }

  throw "Timed out waiting for $Url. Last error: $lastError"
}

function Get-OpenAvatarLocalUrls {
  param(
    [hashtable]$Config,
    [string]$AvatarId = $Config.DefaultAvatarId
  )

  return [ordered]@{
    frontend = "http://127.0.0.1:$($Config.LocalPorts.Frontend)/#/avatars"
    management = "http://127.0.0.1:$($Config.LocalPorts.Management)/health"
    rag = "http://127.0.0.1:$($Config.LocalPorts.Rag)/api/v1/health/ready"
    rtc = "http://127.0.0.1:$($Config.LocalPorts.RTC)/openavatarchat/initconfig"
    avatarChat = "http://127.0.0.1:$($Config.LocalPorts.Frontend)/#/avatars/$AvatarId/chat"
  }
}
