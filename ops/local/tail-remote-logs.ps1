param(
  [string]$SshPassword = $env:OPENAVATAR_SSH_PASSWORD,
  [int]$Lines = 60,
  [switch]$Follow
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$config = Get-OpenAvatarOpsConfig
$arguments = @("$Lines")
if ($Follow) {
  $arguments += '--follow'
}

Invoke-OpenAvatarRemoteScript -Config $config -SshPassword $SshPassword -RemoteScript $config.RemoteTailLogsScript -Arguments $arguments
