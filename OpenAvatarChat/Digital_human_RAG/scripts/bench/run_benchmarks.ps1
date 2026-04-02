param(
    [string]$Python = "C:\Users\JAQ\anaconda3\envs\milvus_test\python.exe"
)

$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $repoRoot

@'
import json
import time
from pathlib import Path

from tests.support import build_test_container

tmp_root = Path("backend/.runtime/benchmarks")
tmp_root.mkdir(parents=True, exist_ok=True)
container = build_test_container(tmp_root / "fixture")
orch = container.retrieval_orchestrator

base = orch.create_base(
    name="BenchmarkBase",
    description="bench",
    namespace="default",
    route="hybrid",
    knowledge_type="manual",
    tags=["bench"],
)
markdown = "# 睡眠卫生\n帮助老人建立规律作息，缓解压力。\n\n## 放松训练\n规律呼吸与放松。"

t0 = time.perf_counter()
orch.ingest_documents(base.base_id, [{"title": "bench.md", "content": markdown, "metadata": {}}])
ingest_ms = round((time.perf_counter() - t0) * 1000, 2)

t1 = time.perf_counter()
result = orch.query(
    query="睡眠 压力",
    mode="auto",
    knowledge_type="manual",
    document_scope="long_doc",
    filters={"base_id": base.base_id},
    debug_trace=True,
)
query_ms = round((time.perf_counter() - t1) * 1000, 2)

t2 = time.perf_counter()
container.graph.invoke(
    {
        "meta": {"request_id": "bench", "user_id": "u001", "session_id": "sess_bench", "turn_id": "turn_bench", "source": "bench"},
        "turn_input": {"input_type": "text", "text_input": "我最近睡不着，压力很大", "client_state": {}},
        "runtime_flags": {"provider": "deepseek"},
    }
)
turn_ms = round((time.perf_counter() - t2) * 1000, 2)

print(json.dumps({"ingest_ms": ingest_ms, "query_ms": query_ms, "turn_ms": turn_ms, "route_used": result["route_used"]}, ensure_ascii=False, indent=2))
'@ | & $Python -
