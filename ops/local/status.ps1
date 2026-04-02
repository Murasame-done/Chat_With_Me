param(
  [string]$SshPassword = $env:OPENAVATAR_SSH_PASSWORD,
  [switch]$Json
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$config = Get-OpenAvatarOpsConfig
$urls = Get-OpenAvatarLocalUrls -Config $config
$portRows = foreach ($entry in $config.LocalPorts.GetEnumerator()) {
  [pscustomobject]@{
    Name = $entry.Key
    Port = $entry.Value
    Listening = (Test-OpenAvatarListeningPort -Port $entry.Value)
  }
}

$urlRows = foreach ($entry in $urls.GetEnumerator()) {
  try {
    $response = Invoke-WebRequest -UseBasicParsing -Uri $entry.Value -TimeoutSec 10
    [pscustomobject]@{
      Name = $entry.Key
      Url = $entry.Value
      StatusCode = $response.StatusCode
    }
  } catch {
    [pscustomobject]@{
      Name = $entry.Key
      Url = $entry.Value
      StatusCode = 'ERR'
    }
  }
}

$remoteStatus = Invoke-OpenAvatarRemoteScript -Config $config -SshPassword $SshPassword -RemoteScript $config.RemoteStatusScript

[pscustomobject]$result = [pscustomobject]@{
  LocalPorts = $portRows
  Urls = $urlRows
  RemoteStatus = ($remoteStatus -join [Environment]::NewLine)
}

if ($Json) {
  $result | ConvertTo-Json -Depth 10
  return
}

"Local Ports"
$portRows | Format-Table -AutoSize | Out-String
"URLs"
$urlRows | Format-Table -AutoSize | Out-String
"Remote Status"
$result.RemoteStatus
