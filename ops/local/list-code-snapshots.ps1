$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'snapshot-common.ps1')

$config = Get-CodeSnapshotConfig
Ensure-CodeSnapshotRepo -Config $config

$items = @()
if (Test-Path $config.SnapshotDataRoot) {
  $directories = Get-ChildItem -Path $config.SnapshotDataRoot -Directory | Sort-Object Name -Descending
  foreach ($dir in $directories) {
    $metadataPath = Join-Path $dir.FullName 'metadata.json'
    $metadata = $null
    if (Test-Path $metadataPath) {
      $metadata = Get-Content -LiteralPath $metadataPath -Raw | ConvertFrom-Json
    }
    $items += [ordered]@{
      snapshotId = $dir.Name
      createdAt = if ($metadata) { $metadata.created_at } else { $dir.CreationTime.ToString('s') }
      label = if ($metadata) { $metadata.label } else { '' }
      path = $dir.FullName
    }
  }
}

$items | ConvertTo-Json -Depth 10
