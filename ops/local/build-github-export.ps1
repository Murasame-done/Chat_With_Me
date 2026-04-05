param(
  [string]$ExportRoot = (Join-Path (Join-Path (Join-Path $PSScriptRoot '..\..') '.codex_tmp\github_export') 'Chat_With_Me')
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Invoke-RobocopySafe {
  param(
    [Parameter(Mandatory = $true)]
    [string]$Source,
    [Parameter(Mandatory = $true)]
    [string]$Destination,
    [string[]]$ExcludeDirs = @(),
    [string[]]$ExcludeFiles = @()
  )

  if (-not (Test-Path $Source)) {
    return
  }

  if (-not (Test-Path $Destination)) {
    New-Item -ItemType Directory -Force -Path $Destination | Out-Null
  }

  $arguments = @(
    $Source,
    $Destination,
    '/E',
    '/R:1',
    '/W:1',
    '/NFL',
    '/NDL',
    '/NJH',
    '/NJS',
    '/NP'
  )

  if ($ExcludeDirs.Count -gt 0) {
    $arguments += '/XD'
    $arguments += $ExcludeDirs
  }

  if ($ExcludeFiles.Count -gt 0) {
    $arguments += '/XF'
    $arguments += $ExcludeFiles
  }

  & robocopy @arguments | Out-Null
  $exitCode = $LASTEXITCODE
  if ($exitCode -ge 8) {
    throw "robocopy failed for $Source -> $Destination with exit code $exitCode"
  }
}

function Copy-FileList {
  param(
    [Parameter(Mandatory = $true)]
    [string]$SourceRoot,
    [Parameter(Mandatory = $true)]
    [string]$DestinationRoot,
    [Parameter(Mandatory = $true)]
    [string[]]$Files
  )

  foreach ($file in $Files) {
    $sourcePath = Join-Path $SourceRoot $file
    if (-not (Test-Path $sourcePath)) {
      continue
    }

    $destinationPath = Join-Path $DestinationRoot $file
    $destinationParent = Split-Path $destinationPath -Parent
    if (-not (Test-Path $destinationParent)) {
      New-Item -ItemType Directory -Force -Path $destinationParent | Out-Null
    }
    Copy-Item -LiteralPath $sourcePath -Destination $destinationPath -Force
  }
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$exportRoot = [System.IO.Path]::GetFullPath($ExportRoot)

if (Test-Path $exportRoot) {
  Remove-Item -LiteralPath $exportRoot -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $exportRoot | Out-Null

# Root docs
Invoke-RobocopySafe -Source (Join-Path $repoRoot 'docs') -Destination (Join-Path $exportRoot 'docs')
Invoke-RobocopySafe -Source (Join-Path $repoRoot 'ops') -Destination (Join-Path $exportRoot 'ops') -ExcludeDirs @(
  (Join-Path $repoRoot 'ops\runtime')
)
Invoke-RobocopySafe -Source (Join-Path $repoRoot 'OpenAvatar_Debug_Bundle') -Destination (Join-Path $exportRoot 'OpenAvatar_Debug_Bundle')

# ChatAvatar publish copy
$chatAvatarSource = Join-Path $repoRoot 'ChatAvatar'
$chatAvatarDestination = Join-Path $exportRoot 'ChatAvatar'
Copy-FileList -SourceRoot $chatAvatarSource -DestinationRoot $chatAvatarDestination -Files @(
  '.dockerignore',
  '.gitattributes',
  '.gitignore',
  '.gitmodules',
  'Dockerfile',
  'Dockerfile.cuda12.8',
  'docker-compose.yml',
  'build_and_run.sh',
  'build_cuda128.sh',
  'install.py',
  'LICENSE',
  'pyproject.toml',
  'README.md',
  'readme_en.md',
  'frontend_api.md',
  '架构.md',
  'run_docker_cuda128.sh',
  'setup.cfg'
)
Invoke-RobocopySafe -Source (Join-Path $chatAvatarSource 'backend') -Destination (Join-Path $chatAvatarDestination 'backend')
Invoke-RobocopySafe -Source (Join-Path $chatAvatarSource 'config') -Destination (Join-Path $chatAvatarDestination 'config')
Invoke-RobocopySafe -Source (Join-Path $chatAvatarSource 'docs') -Destination (Join-Path $chatAvatarDestination 'docs')
Invoke-RobocopySafe -Source (Join-Path $chatAvatarSource 'resource') -Destination (Join-Path $chatAvatarDestination 'resource') -ExcludeDirs @(
  (Join-Path $chatAvatarSource 'resource\avatar\liteavatar')
)
Invoke-RobocopySafe -Source (Join-Path $chatAvatarSource 'scripts') -Destination (Join-Path $chatAvatarDestination 'scripts')
Invoke-RobocopySafe -Source (Join-Path $chatAvatarSource 'src') -Destination (Join-Path $chatAvatarDestination 'src') -ExcludeDirs @(
  (Join-Path $chatAvatarSource 'src\handlers\client\rtc_client\frontend\node_modules'),
  (Join-Path $chatAvatarSource 'src\handlers\client\rtc_client\frontend\dist'),
  (Join-Path $chatAvatarSource 'src\handlers\client\rtc_client\frontend\.vite'),
  (Join-Path $chatAvatarSource 'src\handlers\client\h5_rendering_client\lam_samples'),
  (Join-Path $chatAvatarSource 'src\handlers\avatar\liteavatar\algo\liteavatar\weights'),
  (Join-Path $chatAvatarSource 'src\handlers\avatar\liteavatar\algo\liteavatar\data'),
  (Join-Path $chatAvatarSource 'src\handlers\avatar\musetalk\MuseTalk\assets\demo'),
  (Join-Path $chatAvatarSource 'src\handlers\avatar\musetalk\MuseTalk\data\video'),
  (Join-Path $chatAvatarSource 'src\handlers\vad\silerovad\silero_vad\examples'),
  (Join-Path $chatAvatarSource 'src\handlers\vad\silerovad\silero_vad\src\silero_vad\data'),
  (Join-Path $chatAvatarSource 'src\third_party\gradio_webrtc_videochat\dist'),
  (Join-Path $chatAvatarSource 'src\__pycache__')
) -ExcludeFiles @(
  '*.pyc'
)
Invoke-RobocopySafe -Source (Join-Path $chatAvatarSource 'tests') -Destination (Join-Path $chatAvatarDestination 'tests')

# OpenAvatarChat publish copy
$oacSource = Join-Path $repoRoot 'OpenAvatarChat'
$oacDestination = Join-Path $exportRoot 'OpenAvatarChat'
Copy-FileList -SourceRoot $oacSource -DestinationRoot $oacDestination -Files @(
  '.dockerignore',
  '.gitattributes',
  '.gitignore',
  '.gitmodules',
  'Dockerfile',
  'Dockerfile.cuda12.8',
  'docker-compose.yml',
  'build_and_run.sh',
  'build_cuda128.sh',
  'install.py',
  'launcher.py',
  'LICENSE',
  'pyproject.toml',
  'README.md',
  'readme_cn.md',
  'readme_en.md',
  'run_docker_cuda128.sh',
  'setup.cfg',
  '一键启动必读.md',
  'original_requirements.txt',
  'temp_requirements.txt',
  'uv.lock'
)
Invoke-RobocopySafe -Source (Join-Path $oacSource 'assets') -Destination (Join-Path $oacDestination 'assets')
Invoke-RobocopySafe -Source (Join-Path $oacSource 'backend') -Destination (Join-Path $oacDestination 'backend')
Invoke-RobocopySafe -Source (Join-Path $oacSource 'config') -Destination (Join-Path $oacDestination 'config')
Invoke-RobocopySafe -Source (Join-Path $oacSource 'Digital_human_RAG') -Destination (Join-Path $oacDestination 'Digital_human_RAG')
Invoke-RobocopySafe -Source (Join-Path $oacSource 'docs') -Destination (Join-Path $oacDestination 'docs')
Invoke-RobocopySafe -Source (Join-Path $oacSource 'scripts') -Destination (Join-Path $oacDestination 'scripts')
Invoke-RobocopySafe -Source (Join-Path $oacSource 'src') -Destination (Join-Path $oacDestination 'src') -ExcludeDirs @(
  (Join-Path $oacSource 'src\handlers\avatar\liteavatar\algo\liteavatar\weights'),
  (Join-Path $oacSource 'src\handlers\llm\minicpm\MiniCPM-o\assets'),
  (Join-Path $oacSource 'src\handlers\llm\minicpm\MiniCPM-o\docs'),
  (Join-Path $oacSource 'src\handlers\avatar\musetalk\MuseTalk\data\video'),
  (Join-Path $oacSource 'src\handlers\vad\silerovad\silero_vad\examples'),
  (Join-Path $oacSource 'src\handlers\vad\silerovad\silero_vad\src\silero_vad\data'),
  (Join-Path $oacSource 'src\handlers\client\rtc_client\frontend\dist'),
  (Join-Path $oacSource 'src\third_party\gradio_webrtc_videochat\dist'),
  (Join-Path $oacSource 'src\__pycache__')
) -ExcludeFiles @(
  '*.pyc',
  '*.pb',
  '*.onnx',
  '*.wav',
  '*.pcm',
  '*.zip',
  '*.gif',
  '*.png',
  '*.jpg',
  '*.jpeg',
  '*.pdf'
)
Invoke-RobocopySafe -Source (Join-Path $oacSource 'tests') -Destination (Join-Path $oacDestination 'tests')

[pscustomobject]@{
  ok = $true
  exportRoot = $exportRoot
} | ConvertTo-Json -Depth 3
