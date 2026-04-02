param(
  [string]$SshPassword = $env:OPENAVATAR_SSH_PASSWORD,
  [switch]$StopRedis
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$config = Get-OpenAvatarOpsConfig
$arguments = @()
if ($StopRedis) {
  $arguments += '--with-redis'
}

Invoke-OpenAvatarRemoteScript -Config $config -SshPassword $SshPassword -RemoteScript $config.RemoteStopScript -Arguments $arguments
