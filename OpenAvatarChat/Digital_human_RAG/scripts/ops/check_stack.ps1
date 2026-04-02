param(
    [string]$Python = "C:\Users\JAQ\anaconda3\envs\milvus_test\python.exe"
)

$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $repoRoot

@'
import importlib
import socket
from pathlib import Path

mods = ["redis", "pymilvus", "langsmith", "langgraph", "httpx", "fastapi"]
for name in mods:
    try:
        mod = importlib.import_module(name)
        print(f"[module] {name}: ok {getattr(mod, '__version__', 'n/a')}")
    except Exception as exc:
        print(f"[module] {name}: fail {exc}")

for name, port in [("redis", 6379), ("milvus", 19530)]:
    sock = socket.socket()
    sock.settimeout(2)
    try:
        sock.connect(("127.0.0.1", port))
        print(f"[port] {name}: open {port}")
    except Exception as exc:
        print(f"[port] {name}: closed {port} ({exc})")
    finally:
        sock.close()

for path in [
    Path("models/bge-m3"),
    Path("models"),
    Path("data/knowledge"),
]:
    print(f"[path] {path}: {'ok' if path.exists() else 'missing'}")
'@ | & $Python -
