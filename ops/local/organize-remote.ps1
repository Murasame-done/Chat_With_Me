param(
  [string]$SshPassword = $env:OPENAVATAR_SSH_PASSWORD
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$config = Get-OpenAvatarOpsConfig
Invoke-OpenAvatarRemoteScript -Config $config -SshPassword $SshPassword -RemoteScript $config.RemoteOrganizeScript
