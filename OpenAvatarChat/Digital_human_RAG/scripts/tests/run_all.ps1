param(
    [string]$Python = "C:\Users\JAQ\anaconda3\envs\milvus_test\python.exe",
    [switch]$RunE2E
)

$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $repoRoot
if ($RunE2E) {
    $env:RUN_E2E = "1"
}
& $Python -m pytest -q
