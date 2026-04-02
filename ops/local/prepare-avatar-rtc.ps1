param(
  [string]$AvatarId
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$config = Get-OpenAvatarOpsConfig
$resolvedAvatarId = if ($AvatarId) { $AvatarId } else { $config.DefaultAvatarId }
$uri = "http://127.0.0.1:$($config.LocalPorts.Management)/api/avatars/$([uri]::EscapeDataString($resolvedAvatarId))/rtc/prepare"

$response = Invoke-RestMethod -Method Post -Uri $uri -TimeoutSec 30
$response | ConvertTo-Json -Depth 10
