param(
    [string]$Python = "C:\Users\JAQ\anaconda3\envs\milvus_test\python.exe"
)

$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $repoRoot
& $Python -m pytest tests/integration -q
