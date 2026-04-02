param(
    [Parameter(Mandatory = $true)][string]$BaseId,
    [Parameter(Mandatory = $true)][string]$SourceDir,
    [string]$ApiUrl = "http://127.0.0.1:8000/api/v1"
)

& "$PSScriptRoot\import_md.ps1" -BaseId $BaseId -SourceDir $SourceDir -ApiUrl $ApiUrl -Inline
