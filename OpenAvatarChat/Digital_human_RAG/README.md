# Digital Human Backend

## 项目概览

这个仓库现在是一个“真运行链路优先”的数字人后端原型，核心目标是把下面几件事串起来：

- 会话输入 -> 状态推断 -> 检索上下文 -> DeepSeek 输出 -> 写回长期记忆
- Markdown 知识导入 -> PageIndex 结构树 -> Milvus hybrid 检索
- Redis 运营主存 -> session、知识目录、PageIndex 树、导入任务、长期记忆事件流
- LangSmith tracing -> 请求、图节点、检索和模型调用的可观测性

当前原则：

- 运行时代码不再静默 fallback 到 mock
- Redis 是运营主存
- Milvus 是向量检索层
- PageIndex 首期只支持 Markdown
- ASR / 视频理解仍然是 stub，不在本轮真实化范围

## 目录结构

- [backend/app](/H:/Digital_human/backend/app)
  - 应用代码
- [tests](/H:/Digital_human/tests)
  - 单元/集成/e2e 测试
- [scripts](/H:/Digital_human/scripts)
  - 常用脚本入口
- [data/knowledge](/H:/Digital_human/data/knowledge)
  - 知识文件目录，首期支持 `.md`
- [models](/H:/Digital_human/models)
  - 本地 embedding / reranker 缓存
- [Reference/PageIndex-main](/H:/Digital_human/Reference/PageIndex-main)
  - PageIndex 参考实现

## 建议阅读顺序

1. [config.py](/H:/Digital_human/backend/app/config.py)
2. [dependencies.py](/H:/Digital_human/backend/app/dependencies.py)
3. [main.py](/H:/Digital_human/backend/app/main.py)
4. [routes_sessions.py](/H:/Digital_human/backend/app/api/routes_sessions.py)
5. [routes_knowledge.py](/H:/Digital_human/backend/app/api/routes_knowledge.py)
6. [nodes.py](/H:/Digital_human/backend/app/graph/nodes.py)
7. [retrieval_orchestrator.py](/H:/Digital_human/backend/app/services/retrieval_orchestrator.py)
8. [milvus_adapter.py](/H:/Digital_human/backend/app/services/milvus_adapter.py)
9. [real_milvus_backend.py](/H:/Digital_human/backend/app/services/real_milvus_backend.py)
10. [pageindex_adapter.py](/H:/Digital_human/backend/app/services/pageindex_adapter.py)
11. [deepseek_client.py](/H:/Digital_human/backend/app/services/deepseek_client.py)
12. [knowledge_registry.py](/H:/Digital_human/backend/app/services/knowledge_registry.py)

## 运行架构

### 1. Redis 运营主存

Redis 存这些运行时对象：

- `session:{session_id}`
- `kb:base:{base_id}`
- `kb:doc:{document_id}`
- `kb:docs:{base_id}`
- `pageindex:tree:{document_id}`
- `job:{job_id}`
- `memory:event:{user_id}`
- `user_profile:{user_id}`
- `user_risk:{user_id}`
- `user_recent:{user_id}`
- `schema:milvus:{collection}`

这意味着：

- session 重启后可以回读
- 知识库目录和导入任务不再只存在进程内
- 长期记忆的真源是 Redis 事件流和派生视图

### 2. Milvus collection 设计

固定使用 3 个 collection：

- `dh_sections`
- `dh_chunks`
- `dh_memory`

它们的职责分别是：

- `dh_sections`：章节级结构节点
- `dh_chunks`：细粒度召回文本块
- `dh_memory`：可语义检索的长期记忆镜像

Milvus DB 固定由 `.env` 里的 `MILVUS_DATABASE` 决定，不做按请求切库。

### 3. PageIndex 路由

当前 PageIndex 是 Markdown-first：

- 解析标题树
- 为每个 node 生成 `node_id / level / heading_path / tree_path / line_range`
- 树结构持久化到 Redis 和本地 cache
- 查询时先做确定性节点筛选
- 如果配置允许，可再用 DeepSeek 压缩候选节点

### 4. 检索路由

- `memory/profile/recent_context`：只查 `dh_memory`
- `manual/guide/book/policy/long_doc`：先 PageIndex，再 Milvus
- 其它短文档：直接 Milvus

返回会包含：

- `memory_hits`
- `knowledge_hits`
- `pageindex_hits`
- `trace`
- `source_breakdown`

### 5. DeepSeek 输出

DeepSeek 输出走严格 schema 校验：

- `OutputA`
- `OutputB`

流程是：

1. 要求模型返回 JSON
2. 先做 JSON 解析
3. 再做 Pydantic 校验
4. 失败时做一次 repair retry
5. 再失败就明确报错，不再 merge 到 mock fallback

## LangSmith / tracing

当前 tracing 语义：

- trace：一次 API 请求、一次 session turn、或一次导入任务
- span：其中的单个子步骤，如 `retrieval_node`、`milvus_query`、`deepseek_output_a`

要启用 LangSmith，需要：

- `LANGSMITH_API_KEY`
- `LANGSMITH_TRACING=true`
- `LANGSMITH_PROJECT`

## 配置说明

主要配置分 6 类：

- Redis
- DeepSeek
- LangSmith
- Milvus
- PageIndex / import
- Embedding / reranker

关键变量包括：

- `REDIS_URL`
- `REDIS_REQUIRED`
- `REDIS_KEY_PREFIX`
- `DEEPSEEK_API_KEY`
- `DEEPSEEK_BASE_URL`
- `DEEPSEEK_MODEL`
- `DEEPSEEK_FAIL_FAST`
- `LANGSMITH_API_KEY`
- `LANGSMITH_TRACING`
- `LANGSMITH_PROJECT`
- `MILVUS_HOST`
- `MILVUS_PORT`
- `MILVUS_DATABASE`
- `MILVUS_SECTION_COLLECTION`
- `MILVUS_CHUNK_COLLECTION`
- `MILVUS_MEMORY_COLLECTION`
- `PAGEINDEX_SELECTOR_MODE`
- `KNOWLEDGE_DIR`
- `MODEL_OFFLINE_ONLY`
- `EMBEDDING_MODEL`
- `EMBEDDING_DIMENSION`
- `RERANKER_MODEL`

## 知识导入

首期只支持 `.md`。

方式有两种：

### 1. 小样本直传

调用现有接口：

- `POST /api/v1/knowledge/bases/{base_id}/documents`

### 2. 批量导入任务

创建导入任务：

- `POST /api/v1/knowledge/import-jobs`

查询任务：

- `GET /api/v1/knowledge/import-jobs/{job_id}`

脚本入口：

- [import_md.ps1](/H:/Digital_human/scripts/knowledge/import_md.ps1)
- [rebuild_pageindex.ps1](/H:/Digital_human/scripts/knowledge/rebuild_pageindex.ps1)

如果后续你放的是 PDF/Excel，先转成 Markdown，再走同一条导入链路。

## 健康检查

现在有 3 个健康接口：

- `GET /api/v1/health/live`
- `GET /api/v1/health/ready`
- `GET /api/v1/health`

`/health/ready` 会返回每个依赖的：

- `configured`
- `status`
- `reachable`
- `last_success_at`
- `error_code`
- `details`

## 脚本入口

### 诊断

- [check_stack.ps1](/H:/Digital_human/scripts/ops/check_stack.ps1)
- [probe_deepseek.ps1](/H:/Digital_human/scripts/ops/probe_deepseek.ps1)

### 测试

- [run_unit.ps1](/H:/Digital_human/scripts/tests/run_unit.ps1)
- [run_integration.ps1](/H:/Digital_human/scripts/tests/run_integration.ps1)
- [run_all.ps1](/H:/Digital_human/scripts/tests/run_all.ps1)

### 基准

- [run_benchmarks.ps1](/H:/Digital_human/scripts/bench/run_benchmarks.ps1)

## 测试说明

当前默认测试分层：

- `tests/unit`
- `tests/integration`
- `tests/e2e`

现在默认结果应为：

```powershell
9 passed, 1 skipped
```

运行命令：

```powershell
python -m pytest -q
```

或者直接用脚本：

```powershell
.\scripts\tests\run_all.ps1
```

说明：

- 单元/集成测试使用显式注入的 `fakeredis + StaticDeepSeekProvider + in-memory milvus backend`
- 这样测试可重复，但运行时代码不再保留隐式 mock fallback
- e2e 仍然需要你把真实外部服务和 `.env` 准备好

## 当前限制

- Redis / Milvus 本机服务默认未必已启动，需要你先拉起
- DeepSeek live probe 会消耗额度，因此默认只在显式脚本里探测
- PDF/Excel 还没有直接接入主后端，只支持“先转 Markdown 再导入”
- ASR / 视频理解仍是 stub