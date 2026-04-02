param(
    [string]$Python = "C:\Users\JAQ\anaconda3\envs\milvus_test\python.exe"
)

$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $repoRoot

@'
import os
import httpx

api_key = os.getenv("DEEPSEEK_API_KEY")
base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

if not api_key:
    raise SystemExit("DEEPSEEK_API_KEY is missing.")

payload = {
    "model": model,
    "temperature": 0,
    "response_format": {"type": "json_object"},
    "messages": [
        {"role": "system", "content": "Return only JSON."},
        {"role": "user", "content": 'Return {"ok": true, "provider": "deepseek"}.'},
    ],
}

with httpx.Client(base_url=base_url, timeout=30) as client:
    resp = client.post(
        "/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
    )
    resp.raise_for_status()
    print(resp.json()["choices"][0]["message"]["content"])
'@ | & $Python -
