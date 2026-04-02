param(
    [string]$Python = "C:\Users\JAQ\anaconda3\envs\milvus_test\python.exe"
)

$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $repoRoot
$env:RUN_LIVE = "1"
& $Python -m pytest -m live -q
