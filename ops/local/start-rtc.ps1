param(
  [string]$SshPassword = $env:OPENAVATAR_SSH_PASSWORD,
  [string]$ConfigFile,
  [string]$AvatarId
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$config = Get-OpenAvatarOpsConfig
$resolvedAvatarId = if ($AvatarId) { $AvatarId } else { $config.DefaultAvatarId }
$resolvedConfigFile = if ($ConfigFile) { $ConfigFile } else { "$($config.RemoteChatRoot)/OpenAvatarChat/config/avatar_$resolvedAvatarId.yaml" }

Invoke-OpenAvatarRemoteScript -Config $config -SshPassword $SshPassword -RemoteScript $config.RemoteStartRtcScript -Arguments @($resolvedConfigFile)
