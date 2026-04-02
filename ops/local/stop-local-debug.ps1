param(
  [switch]$StopRemote,
  [string]$SshPassword = $env:OPENAVATAR_SSH_PASSWORD
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$config = Get-OpenAvatarOpsConfig
$ports = @(
  $config.LocalPorts.Frontend,
  $config.LocalPorts.Management,
  $config.LocalPorts.Rag,
  $config.LocalPorts.RTC,
  $config.LocalPorts.Turn
)

$stoppedProcessIds = Stop-OpenAvatarPortOwners -Ports $ports

if ($StopRemote) {
  & (Join-Path $PSScriptRoot 'stop-remote.ps1') -SshPassword $SshPassword | Out-Null
}

[ordered]@{
  ok = $true
  ports = $ports
  stoppedProcessIds = $stoppedProcessIds
  remoteStopped = [bool]$StopRemote
} | ConvertTo-Json -Depth 5
