param(
    [Parameter(Mandatory = $true)][string]$BaseId,
    [Parameter(Mandatory = $true)][string]$SourceDir,
    [string]$ApiUrl = "http://127.0.0.1:8000/api/v1",
    [switch]$Inline
)

$body = @{
    schema_version = "2.0"
    meta = @{
        source = "script"
    }
    payload = @{
        base_id = $BaseId
        source_dir = $SourceDir
        files = @()
        inline = [bool]$Inline
    }
    extensions = @{}
} | ConvertTo-Json -Depth 8

Invoke-RestMethod -Uri "$ApiUrl/knowledge/import-jobs" -Method Post -ContentType "application/json" -Body $body
