param(
  [string]$Label = ''
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'snapshot-common.ps1')

$trimmedLabel = if ($null -eq $Label) { '' } else { $Label.Trim() }

$config = Get-CodeSnapshotConfig
Ensure-CodeSnapshotRepo -Config $config

$snapshotId = New-CodeSnapshotId -Label $Label
$snapshotRoot = Join-Path $config.SnapshotDataRoot $snapshotId
if (Test-Path $snapshotRoot) {
  throw "Snapshot already exists: $snapshotRoot"
}
New-Item -ItemType Directory -Force -Path $snapshotRoot | Out-Null

$savedEntries = New-Object System.Collections.Generic.List[object]
foreach ($entry in $config.Entries) {
  $sourcePath = Join-Path $config.RepoRoot $entry.relative_path
  if (-not (Test-Path $sourcePath)) {
    continue
  }

  $destinationPath = Join-Path $snapshotRoot $entry.relative_path
  $destinationParent = Split-Path $destinationPath -Parent
  if (-not (Test-Path $destinationParent)) {
    New-Item -ItemType Directory -Force -Path $destinationParent | Out-Null
  }

  if ($entry.type -eq 'directory') {
    Invoke-CodeSnapshotRobocopy `
      -Source $sourcePath `
      -Destination $destinationPath `
      -ExcludeDirNames $config.ExcludeDirNames
  } else {
    Copy-Item -LiteralPath $sourcePath -Destination $destinationPath -Force
  }

  $savedEntries.Add([pscustomobject]@{
      type = $entry.type
      relative_path = $entry.relative_path
    }) | Out-Null
}

$metadata = [pscustomobject]@{
  snapshot_id = $snapshotId
  label = $trimmedLabel
  created_at = (Get-Date).ToString('s')
  repo_root = $config.RepoRoot
  entries = @($savedEntries.ToArray())
}
$metadata | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $snapshotRoot 'metadata.json') -Encoding UTF8

git -C $config.SnapshotRepoRoot add --all
$pending = git -C $config.SnapshotRepoRoot diff --cached --name-only
if ([string]::IsNullOrWhiteSpace(($pending -join '').Trim())) {
  throw 'No snapshot content was staged.'
}

$commitMessage = if ([string]::IsNullOrWhiteSpace($trimmedLabel)) {
  "snapshot: $snapshotId"
} else {
  "snapshot: $snapshotId $trimmedLabel"
}
git -C $config.SnapshotRepoRoot commit -m $commitMessage | Out-Null
$commitHash = git -C $config.SnapshotRepoRoot rev-parse HEAD

[pscustomobject]@{
  ok = $true
  snapshotId = $snapshotId
  snapshotRoot = $snapshotRoot
  snapshotRepo = $config.SnapshotRepoRoot
  commit = $commitHash.Trim()
} | ConvertTo-Json -Depth 10
