param(
  [string]$SshPassword = $env:OPENAVATAR_SSH_PASSWORD
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$config = Get-OpenAvatarOpsConfig
Ensure-OpenAvatarRuntimeDir -Config $config
Set-OpenAvatarSshEnvironment -SshPassword $SshPassword -Config $config | Out-Null

$localRemoteOps = Join-Path $config.OpsRoot 'remote'
if (-not (Test-Path $localRemoteOps)) {
  throw "Remote ops directory not found: $localRemoteOps"
}

& ssh.exe '-o' 'StrictHostKeyChecking=no' '-p' "$($config.SshPort)" $config.SshTarget "mkdir -p $(ConvertTo-BashSingleQuoted -Value $config.RemoteOpsRoot)"
& scp.exe '-r' '-o' 'StrictHostKeyChecking=no' '-P' "$($config.SshPort)" $localRemoteOps "$($config.SshTarget):$($config.RemoteOpsRoot)/"
& ssh.exe '-o' 'StrictHostKeyChecking=no' '-p' "$($config.SshPort)" $config.SshTarget "find $(ConvertTo-BashSingleQuoted -Value $config.RemoteOpsScriptsRoot) -maxdepth 1 -type f -name '*.sh' -exec chmod +x {} +"

$localRootWrappers = Join-Path $localRemoteOps 'root'
if (Test-Path $localRootWrappers) {
  foreach ($wrapper in (Get-ChildItem -Path $localRootWrappers -File -Filter '*.sh')) {
    & scp.exe '-o' 'StrictHostKeyChecking=no' '-P' "$($config.SshPort)" $wrapper.FullName "$($config.SshTarget):$($config.RemoteChatRoot)/$($wrapper.Name)"
  }
  & ssh.exe '-o' 'StrictHostKeyChecking=no' '-p' "$($config.SshPort)" $config.SshTarget "find $(ConvertTo-BashSingleQuoted -Value $config.RemoteChatRoot) -maxdepth 1 -type f -name '*.sh' -exec chmod +x {} +"
}

$result = [ordered]@{
  ok = $true
  localRemoteOps = $localRemoteOps
  remoteOpsRoot = $config.RemoteOpsRoot
  remoteRoot = $config.RemoteChatRoot
}

$result | ConvertTo-Json -Depth 5
