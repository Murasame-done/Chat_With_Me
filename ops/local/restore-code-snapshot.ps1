param(
  [Parameter(Mandatory = $true)]
  [string]$SnapshotId
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'snapshot-common.ps1')

$config = Get-CodeSnapshotConfig
Ensure-CodeSnapshotRepo -Config $config

$snapshotRoot = Join-Path $config.SnapshotDataRoot $SnapshotId
if (-not (Test-Path $snapshotRoot)) {
  throw "Snapshot not found: $snapshotRoot"
}

$metadataPath = Join-Path $snapshotRoot 'metadata.json'
if (-not (Test-Path $metadataPath)) {
  throw "Snapshot metadata not found: $metadataPath"
}

$metadata = Get-Content -LiteralPath $metadataPath -Raw | ConvertFrom-Json
$restoredEntries = New-Object System.Collections.Generic.List[string]

foreach ($entry in $metadata.entries) {
  $relativePath = [string]$entry.relative_path
  $sourcePath = Join-Path $snapshotRoot $relativePath
  $destinationPath = Join-Path $config.RepoRoot $relativePath

  if (-not (Test-CodeSnapshotPathInsideRepo -RepoRoot $config.RepoRoot -Path $destinationPath)) {
    throw "Refusing to restore outside repo root: $destinationPath"
  }

  if (-not (Test-Path $sourcePath)) {
    continue
  }

  if ($entry.type -eq 'directory') {
    Invoke-CodeSnapshotRobocopy `
      -Source $sourcePath `
      -Destination $destinationPath `
      -ExcludeDirNames $config.ExcludeDirNames `
      -Mirror
  } else {
    $destinationParent = Split-Path $destinationPath -Parent
    if (-not (Test-Path $destinationParent)) {
      New-Item -ItemType Directory -Force -Path $destinationParent | Out-Null
    }
    Copy-Item -LiteralPath $sourcePath -Destination $destinationPath -Force
  }

  $restoredEntries.Add($relativePath) | Out-Null
}

[ordered]@{
  ok = $true
  snapshotId = $SnapshotId
  snapshotRoot = $snapshotRoot
  restoredEntries = @($restoredEntries)
} | ConvertTo-Json -Depth 10
