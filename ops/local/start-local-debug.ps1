param(
  [string]$SshPassword = $env:OPENAVATAR_SSH_PASSWORD,
  [switch]$SyncRemoteOps,
  [switch]$RestartRemote
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$config = Get-OpenAvatarOpsConfig
Ensure-OpenAvatarRuntimeDir -Config $config
Set-OpenAvatarSshEnvironment -SshPassword $SshPassword -Config $config | Out-Null

if ($SyncRemoteOps) {
  & (Join-Path $PSScriptRoot 'sync-remote-ops.ps1') -SshPassword $SshPassword | Out-Null
}

if ($RestartRemote) {
  & (Join-Path $PSScriptRoot 'restart-remote.ps1') -SshPassword $SshPassword | Out-Null
}

if (-not (Test-Path $config.FrontendViteCmd)) {
  throw "Vite launcher not found: $($config.FrontendViteCmd)"
}

$sshStdout = Join-Path $config.RuntimeDir 'ssh_tunnel.out.log'
$sshStderr = Join-Path $config.RuntimeDir 'ssh_tunnel.err.log'
$sshTurnStdout = Join-Path $config.RuntimeDir 'ssh_tunnel_turn.out.log'
$sshTurnStderr = Join-Path $config.RuntimeDir 'ssh_tunnel_turn.err.log'
$frontendStdout = Join-Path $config.RuntimeDir 'frontend_dev.out.log'
$frontendStderr = Join-Path $config.RuntimeDir 'frontend_dev.err.log'

if (-not (Test-OpenAvatarListeningPort -Port $config.LocalPorts.Management) -or
    -not (Test-OpenAvatarListeningPort -Port $config.LocalPorts.Rag) -or
    -not (Test-OpenAvatarListeningPort -Port $config.LocalPorts.RTC)) {
  Start-OpenAvatarBackgroundProcess `
    -FilePath 'ssh.exe' `
    -ArgumentList @(
      '-o', 'StrictHostKeyChecking=no',
      '-N',
      '-L', "$($config.LocalPorts.Management):127.0.0.1:8000",
      '-L', "$($config.LocalPorts.Rag):127.0.0.1:9000",
      '-L', "$($config.LocalPorts.RTC):127.0.0.1:8282",
      '-p', "$($config.SshPort)",
      $config.SshTarget
    ) `
    -WorkingDirectory $config.RepoRoot `
    -StdoutPath $sshStdout `
    -StderrPath $sshStderr
}

if (-not (Test-OpenAvatarListeningPort -Port $config.LocalPorts.Turn)) {
  Start-OpenAvatarBackgroundProcess `
    -FilePath 'ssh.exe' `
    -ArgumentList @(
      '-o', 'StrictHostKeyChecking=no',
      '-N',
      '-L', "$($config.LocalPorts.Turn):127.0.0.1:3478",
      '-p', "$($config.SshPort)",
      $config.SshTarget
    ) `
    -WorkingDirectory $config.RepoRoot `
    -StdoutPath $sshTurnStdout `
    -StderrPath $sshTurnStderr
}

if (-not (Test-OpenAvatarListeningPort -Port $config.LocalPorts.Frontend)) {
  Start-OpenAvatarBackgroundProcess `
    -FilePath $config.FrontendViteCmd `
    -ArgumentList @('--host', '127.0.0.1', '--port', "$($config.LocalPorts.Frontend)") `
    -WorkingDirectory $config.FrontendDir `
    -StdoutPath $frontendStdout `
    -StderrPath $frontendStderr
}

$urls = Get-OpenAvatarLocalUrls -Config $config
Wait-OpenAvatarHttp -Url $urls.frontend
Wait-OpenAvatarHttp -Url $urls.management
Wait-OpenAvatarHttp -Url $urls.rag
Wait-OpenAvatarHttp -Url $urls.rtc

[ordered]@{
  ok = $true
  frontend = $urls.frontend
  management = $urls.management
  rag = $urls.rag
  rtc = $urls.rtc
  avatarChat = $urls.avatarChat
  runtimeDir = $config.RuntimeDir
} | ConvertTo-Json -Depth 10
