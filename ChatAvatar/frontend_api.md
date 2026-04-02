# ChatAvatar Frontend API

适用目录：`ChatAvatar`

本文档把接口分成两层：

- 用户可直接使用的接口：前端页面直接调的接口，主要是数字人管理、会话启动、会话聊天、状态检查
- 后端内部调用接口：主后台为了创建知识库、导入知识、执行检索而调用的 RAG 服务接口，普通用户页一般不直接调

当前项目实际上由两套服务组成：

- 管理与运行服务：`ChatAvatar/backend`，基准路径是 `/api/...`
- RAG 与对话服务：`ChatAvatar/Digital_human_RAG`，基准路径是 `/api/v1/...`

---

## 1. 系统分层

### 1.1 用户层接口

面向前端页面，主要包括：

- 数字人创建、列表、详情、编辑、删除
- 基础配置查询
- 运行会话创建、查看、暂停、恢复、结束、删除
- 对话会话创建、发送消息、结束对话
- 健康检查与进入页面时的状态检查

### 1.2 后端内部接口

主要由 `backend/services/avatar_manager.py` 在数字人创建或更新时调用：

- 创建知识库
- 导入 persona 和初始知识
- 查询知识库状态
- 统一检索
- 导入任务管理

说明：

- 前端可以保留这些接口文档，方便后续做知识库管理页或后台调试页
- 但普通用户界面不建议直接暴露这些低层检索接口

---

## 2. 公共约定

### 2.1 服务地址

示例：

```text
管理服务: http://localhost:8000
RAG 服务: http://localhost:9000
```

### 2.2 Content-Type

JSON 接口默认：

```http
Content-Type: application/json
```

创建数字人接口例外，使用：

```http
Content-Type: multipart/form-data
```

### 2.3 RAG 服务 Envelope

`/api/v1/...` 下的大多数 POST 接口统一使用：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_001",
    "user_id": "user_001",
    "session_id": null,
    "turn_id": null,
    "timestamp": "2026-03-28T12:00:00+08:00",
    "source": "web"
  },
  "payload": {},
  "extensions": {}
}
```

字段建议：

- `schema_version` 固定传 `2.0`
- `meta.request_id` 由前端生成 UUID 或唯一请求号
- `meta.source` 建议稳定传 `web`、`admin`、`service` 之一
- `extensions` 作为预留扩展字段，允许为空对象

### 2.4 管理服务返回格式

`/api/...` 下接口通常直接返回对象或数组，不包 envelope。

示例：

```json
{
  "id": "avatar_xxx",
  "name": "心理陪伴阿姨",
  "persona": "你是一位温和耐心的陪伴型数字人"
}
```

### 2.5 错误格式

管理服务常见错误：

```json
{
  "detail": "Avatar not found"
}
```

RAG 服务常见业务错误：

```json
{
  "schema_version": "2.0",
  "meta": {
    "status": "error"
  },
  "payload": {
    "code": "QDRANT_NOT_CONFIGURED",
    "message": "Qdrant Cloud URL is not configured.",
    "details": {}
  }
}
```

---

## 3. 用户可直接使用的接口

这一节是前端页面的主文档。

### 3.1 健康检查接口

#### 3.1.1 管理服务健康检查

`GET /health`

用途：

- 首页或管理台判断数字人管理服务是否存活
- 进入数字人列表页前做基础检查

响应示例：

```json
{
  "status": "healthy",
  "service": "OpenAvatarChat Backend"
}
```

#### 3.1.2 RAG 服务就绪检查

`GET /api/v1/health/ready`

用途：

- 用户点进某个数字人时检查 Redis、DeepSeek、Qdrant 等依赖是否可用
- 聊天页加载时判断是否允许开始会话

响应示例：

```json
{
  "schema_version": "2.0",
  "payload": {
    "name": "Digital Human Backend",
    "env": "dev",
    "status": "ready",
    "services": {
      "redis": {
        "configured": true,
        "status": "ready",
        "reachable": true,
        "last_success_at": "2026-03-28T12:00:00+08:00",
        "error_code": null,
        "details": {}
      },
      "deepseek": {
        "configured": true,
        "status": "ready",
        "reachable": true,
        "last_success_at": "2026-03-28T12:00:00+08:00",
        "error_code": null,
        "details": {}
      },
      "qdrant": {
        "configured": true,
        "status": "ready",
        "reachable": true,
        "last_success_at": "2026-03-28T12:00:00+08:00",
        "error_code": null,
        "details": {}
      }
    }
  }
}
```

说明：

- `payload.status` 可能是 `ready` 或 `degraded`
- 前端可以把 `services` 渲染成状态卡片

### 3.2 数字人接口

#### 3.2.1 获取基础配置列表

`GET /api/avatars/configs/base`

用途：

- 创建数字人页初始化下拉选项
- 编辑数字人页回显配置候选项

响应示例：

```json
[
  {
    "id": "liteavatar_bailian",
    "name": "LiteAvatar + Bailian TTS 配置",
    "render_model": "LiteAvatar",
    "tts_model": "Bailian CosyVoice",
    "default_voice": "longxiaochun",
    "description": "LiteAvatar + Bailian TTS 配置"
  },
  {
    "id": "musetalk_edgetts",
    "name": "MuseTalk + Edge TTS 配置",
    "render_model": "MuseTalk",
    "tts_model": "Edge TTS",
    "default_voice": "zh-CN-XiaoxiaoNeural",
    "description": "MuseTalk + Edge TTS 配置"
  }
]
```

#### 3.2.2 创建数字人

`POST /api/avatars/`

用途：

- 用户创建一个新的数字人
- 如果 `session_type=persistent` 且 `llm_type=Digital Human RAG`，后台会进一步为该数字人注册知识库

请求格式：`multipart/form-data`

字段示例：

```text
name=心理陪伴阿姨
persona=你是一位温和耐心的陪伴型数字人，擅长老年心理陪伴。
session_type=persistent
base_config=liteavatar_bailian
tts_voice=longxiaochun
rag_api_url=http://localhost:9000
rag_api_key=
llm_type=Digital Human RAG
initial_knowledge=擅长睡眠支持、压力疏导、情绪陪伴。
avatar_image_url=
avatar_image=<binary file>
```

返回示例：

```json
{
  "id": "1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd",
  "name": "心理陪伴阿姨",
  "persona": "你是一位温和耐心的陪伴型数字人，擅长老年心理陪伴。",
  "session_type": "persistent",
  "base_config": "liteavatar_bailian",
  "tts_voice": "longxiaochun",
  "created_at": "2026-03-28T12:00:00",
  "updated_at": "2026-03-28T12:00:00",
  "config_file": "config/avatar_1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd.yaml",
  "rag_api_url": "http://localhost:9000",
  "llm_type": "Digital Human RAG",
  "knowledge_base_id": "kb_7a98fdc254",
  "avatar_image_url": "/static/temp_avatar_images/8f2137b3c0abce11.png"
}
```

字段说明：

- `knowledge_base_id` 仅在持久型数字人成功注册到 RAG 时有值
- `avatar_image_url` 可以是上传后生成的静态地址

#### 3.2.3 获取数字人列表

`GET /api/avatars/`

用途：

- 数字人首页卡片列表
- 管理后台数字人管理页

响应示例：

```json
[
  {
    "id": "1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd",
    "name": "心理陪伴阿姨",
    "persona": "你是一位温和耐心的陪伴型数字人，擅长老年心理陪伴。",
    "session_type": "persistent",
    "base_config": "liteavatar_bailian",
    "tts_voice": "longxiaochun",
    "created_at": "2026-03-28T12:00:00",
    "updated_at": "2026-03-28T12:10:00",
    "config_file": "config/avatar_1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd.yaml",
    "rag_api_url": "http://localhost:9000",
    "llm_type": "Digital Human RAG",
    "knowledge_base_id": "kb_7a98fdc254",
    "avatar_image_url": "/static/temp_avatar_images/8f2137b3c0abce11.png"
  }
]
```

卡片建议使用字段：

- `avatar_image_url`
- `name`
- `session_type`
- `base_config`
- `llm_type`
- `updated_at`

#### 3.2.4 获取数字人详情

`GET /api/avatars/{avatar_id}`

用途：

- 数字人详情页
- 编辑页回显
- 会话开始前的摘要信息展示

响应示例：

```json
{
  "id": "1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd",
  "name": "心理陪伴阿姨",
  "persona": "你是一位温和耐心的陪伴型数字人，擅长老年心理陪伴。",
  "session_type": "persistent",
  "base_config": "liteavatar_bailian",
  "tts_voice": "longxiaochun",
  "created_at": "2026-03-28T12:00:00",
  "updated_at": "2026-03-28T12:10:00",
  "config_file": "config/avatar_1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd.yaml",
  "rag_api_url": "http://localhost:9000",
  "llm_type": "Digital Human RAG",
  "knowledge_base_id": "kb_7a98fdc254",
  "avatar_image_url": "/static/temp_avatar_images/8f2137b3c0abce11.png"
}
```

#### 3.2.5 更新数字人

`PUT /api/avatars/{avatar_id}`

请求格式：`application/json`

请求示例：

```json
{
  "name": "心理陪伴阿姨",
  "persona": "你是一位温和耐心的陪伴型数字人，回答时优先安抚和澄清。",
  "session_type": "persistent",
  "base_config": "liteavatar_bailian",
  "tts_voice": "longxiaochun",
  "rag_api_url": "http://localhost:9000",
  "rag_api_key": null,
  "llm_type": "Digital Human RAG",
  "initial_knowledge": "擅长睡眠支持、压力疏导、情绪陪伴。",
  "avatar_image_url": "/static/temp_avatar_images/8f2137b3c0abce11.png"
}
```

响应示例：

```json
{
  "id": "1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd",
  "name": "心理陪伴阿姨",
  "persona": "你是一位温和耐心的陪伴型数字人，回答时优先安抚和澄清。",
  "session_type": "persistent",
  "base_config": "liteavatar_bailian",
  "tts_voice": "longxiaochun",
  "created_at": "2026-03-28T12:00:00",
  "updated_at": "2026-03-28T12:20:00",
  "config_file": "config/avatar_1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd.yaml",
  "rag_api_url": "http://localhost:9000",
  "llm_type": "Digital Human RAG",
  "knowledge_base_id": "kb_7a98fdc254",
  "avatar_image_url": "/static/temp_avatar_images/8f2137b3c0abce11.png"
}
```

#### 3.2.6 删除数字人

`DELETE /api/avatars/{avatar_id}`

用途：

- 删除数字人配置和本地记录

响应示例：

```json
{
  "message": "Avatar deleted successfully"
}
```

注意：

- 当前代码删除本地记录时，不会完全删除 RAG 侧已创建的知识库
- 前端文案不要承诺“连知识库一起彻底删除”

### 3.3 运行会话接口

这一组接口属于主后台的运行会话，不是 RAG 聊天 turn 接口。建议把它理解为“用户进入某个数字人的一次运行实例”。

#### 3.3.1 创建运行会话

`POST /api/sessions/`

请求示例：

```json
{
  "avatar_id": "1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd",
  "session_name": "3月28日下午体验会话"
}
```

响应示例：

```json
{
  "id": "b929ccf7-875a-4f58-8c24-2a5c9deca421",
  "avatar_id": "1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd",
  "session_name": "3月28日下午体验会话",
  "status": "active",
  "created_at": "2026-03-28T12:30:00",
  "updated_at": "2026-03-28T12:30:00",
  "config_file": "config/session_b929ccf7-875a-4f58-8c24-2a5c9deca421.yaml"
}
```

#### 3.3.2 获取运行会话列表

`GET /api/sessions/`

响应示例：

```json
[
  {
    "id": "b929ccf7-875a-4f58-8c24-2a5c9deca421",
    "avatar_id": "1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd",
    "session_name": "3月28日下午体验会话",
    "status": "active",
    "created_at": "2026-03-28T12:30:00",
    "updated_at": "2026-03-28T12:30:00",
    "config_file": "config/session_b929ccf7-875a-4f58-8c24-2a5c9deca421.yaml"
  }
]
```

#### 3.3.3 获取运行会话详情

`GET /api/sessions/{session_id}`

响应示例：

```json
{
  "id": "b929ccf7-875a-4f58-8c24-2a5c9deca421",
  "avatar_id": "1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd",
  "session_name": "3月28日下午体验会话",
  "status": "active",
  "created_at": "2026-03-28T12:30:00",
  "updated_at": "2026-03-28T12:30:00",
  "config_file": "config/session_b929ccf7-875a-4f58-8c24-2a5c9deca421.yaml"
}
```

#### 3.3.4 更新运行会话状态

`PUT /api/sessions/{session_id}/status?status=active|paused|ended`

请求示例：

```http
PUT /api/sessions/b929ccf7-875a-4f58-8c24-2a5c9deca421/status?status=paused
```

响应示例：

```json
{
  "message": "Session status updated to paused"
}
```

#### 3.3.5 删除运行会话

`DELETE /api/sessions/{session_id}`

响应示例：

```json
{
  "message": "Session deleted successfully"
}
```

### 3.4 用户聊天接口

这一组接口属于 `Digital_human_RAG` 的聊天会话。

#### 3.4.1 创建聊天会话

`POST /api/v1/sessions`

请求示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_session_create_001",
    "user_id": "user_001",
    "session_id": null,
    "turn_id": null,
    "timestamp": "2026-03-28T12:31:00+08:00",
    "source": "web"
  },
  "payload": {
    "user_id": "user_001",
    "avatar_id": "1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd",
    "profile_seed": {
      "user_id": "user_001",
      "avatar_id": "1d3c7f6a-17d8-4a65-a7ff-2ee4385d03dd",
      "scene": "chat_room"
    }
  },
  "extensions": {}
}
```

响应示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_session_create_001",
    "user_id": "user_001",
    "session_id": "sess_1fa875a4a84d",
    "turn_id": null,
    "timestamp": "2026-03-28T12:31:00+08:00",
    "source": "web",
    "status": "ok"
  },
  "payload": {
    "session_id": "sess_1fa875a4a84d",
    "thread_id": "sess_1fa875a4a84d"
  }
}
```

#### 3.4.2 提交一轮消息

`POST /api/v1/sessions/{session_id}/turns`

文本输入请求示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_turn_001",
    "user_id": "user_001",
    "session_id": "sess_1fa875a4a84d",
    "turn_id": null,
    "timestamp": "2026-03-28T12:32:00+08:00",
    "source": "web"
  },
  "payload": {
    "input_type": "text",
    "text_input": "我最近总是睡不好，也有点焦虑。",
    "client_state": {
      "camera_enabled": true,
      "mic_enabled": true,
      "camera_device_id": "camera_01",
      "mic_device_id": "mic_01",
      "rtc_mode": "webrtc"
    }
  },
  "extensions": {
    "provider_raw": {},
    "feature_candidates": {}
  }
}
```

响应示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_turn_001",
    "user_id": "user_001",
    "session_id": "sess_1fa875a4a84d",
    "turn_id": "turn_0f0b20f881c1",
    "timestamp": "2026-03-28T12:32:00+08:00",
    "source": "web",
    "status": "ok"
  },
  "payload": {
    "dialog_state": {
      "stage": "exploration"
    },
    "current_psych_state": {
      "emotion": {
        "dominant": "anxiety"
      }
    },
    "retrieval_context": {
      "route_used": "hybrid",
      "memory_hits": [],
      "knowledge_hits": [],
      "pageindex_hits": [],
      "trace": {
        "route_decisions": [
          "pageindex",
          "qdrant"
        ]
      },
      "source_breakdown": {
        "memory_hits": 0,
        "knowledge_hits": 0,
        "pageindex_hits": 0
      }
    },
    "output_a": {
      "response": {
        "reply_text": "听起来你现在承受了不少压力，我会陪你一步一步说清楚。最近哪件事最让你放不下？",
        "reply_type": "empathy_plus_probe",
        "follow_up_question": "最近哪件事最让你放不下？",
        "tts_style": {},
        "avatar_action": {}
      },
      "safety": {}
    },
    "output_b": {
      "memory_update": {
        "short_term_summary": "用户表达了压力和失眠线索，建议继续温和追问。",
        "facts_to_store": []
      },
      "dialog_state_update": {
        "stage": "exploration"
      }
    }
  },
  "extensions": {
    "provider_raw": {},
    "feature_candidates": {}
  }
}
```

前端主渲染字段：

- 回复正文：`payload.output_a.response.reply_text`
- 推荐追问：`payload.output_a.response.follow_up_question`
- 阶段标签：`payload.dialog_state.stage`
- 调试信息：`payload.retrieval_context`

#### 3.4.3 结束聊天会话

`POST /api/v1/sessions/{session_id}/end`

请求示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_end_001",
    "user_id": "user_001",
    "session_id": "sess_1fa875a4a84d",
    "turn_id": null,
    "timestamp": "2026-03-28T12:40:00+08:00",
    "source": "web"
  },
  "payload": {
    "save_history": true
  },
  "extensions": {}
}
```

响应示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_end_001",
    "user_id": "user_001",
    "session_id": "sess_1fa875a4a84d",
    "turn_id": null,
    "timestamp": "2026-03-28T12:40:00+08:00",
    "source": "web",
    "status": "ok"
  },
  "payload": {
    "session_id": "sess_1fa875a4a84d",
    "ended": true
  }
}
```

### 3.5 配置中心接口

这组接口更适合管理后台，不建议放到普通用户首页，但可以保留给管理员页面。

#### 3.5.1 创建配置

`POST /api/configs/`

请求示例：

```json
{
  "name": "老年心理陪伴默认配置",
  "description": "LiteAvatar + Bailian + RAG 默认配置",
  "config_data": {
    "base_config": "liteavatar_bailian",
    "llm_type": "Digital Human RAG",
    "tts_voice": "longxiaochun"
  }
}
```

响应示例：

```json
{
  "id": "cfg_001",
  "name": "老年心理陪伴默认配置",
  "description": "LiteAvatar + Bailian + RAG 默认配置",
  "config_data": {
    "base_config": "liteavatar_bailian",
    "llm_type": "Digital Human RAG",
    "tts_voice": "longxiaochun"
  },
  "created_at": "2026-03-28T12:00:00",
  "updated_at": "2026-03-28T12:00:00"
}
```

#### 3.5.2 获取配置列表

`GET /api/configs/`

响应示例：

```json
[
  {
    "id": "cfg_001",
    "name": "老年心理陪伴默认配置",
    "description": "LiteAvatar + Bailian + RAG 默认配置",
    "config_data": {
      "base_config": "liteavatar_bailian",
      "llm_type": "Digital Human RAG",
      "tts_voice": "longxiaochun"
    },
    "created_at": "2026-03-28T12:00:00",
    "updated_at": "2026-03-28T12:00:00"
  }
]
```

#### 3.5.3 获取配置详情

`GET /api/configs/{config_id}`

#### 3.5.4 更新配置

`PUT /api/configs/{config_id}`

请求体和创建配置一致。

#### 3.5.5 删除配置

`DELETE /api/configs/{config_id}`

响应示例：

```json
{
  "message": "Config deleted successfully"
}
```

---

## 4. 后端内部调用接口

这一节主要描述 `ChatAvatar/backend` 与 `Digital_human_RAG` 的服务间调用关系。

### 4.1 创建知识库

`POST /api/v1/knowledge/bases`

调用场景：

- 创建持久型数字人时，`AvatarManager._register_avatar_to_rag()` 自动调用

请求示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "kb_create_avatar_001",
    "timestamp": "2026-03-28T12:00:00+08:00",
    "source": "openavatarchat"
  },
  "payload": {
    "name": "心理陪伴阿姨_knowledge_base",
    "description": "Knowledge base for avatar 心理陪伴阿姨 (avatar_001)",
    "namespace": "avatar_001",
    "route": "auto",
    "knowledge_type": "avatar_knowledge",
    "tags": [
      "avatar",
      "knowledge",
      "personalized"
    ]
  },
  "extensions": {}
}
```

响应示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "kb_create_avatar_001",
    "status": "ok"
  },
  "payload": {
    "base_id": "kb_7a98fdc254",
    "name": "心理陪伴阿姨_knowledge_base",
    "description": "Knowledge base for avatar 心理陪伴阿姨 (avatar_001)",
    "namespace": "avatar_001",
    "route": "hybrid",
    "knowledge_type": "avatar_knowledge",
    "tags": [
      "avatar",
      "knowledge",
      "personalized"
    ],
    "created_at": "2026-03-28T12:00:00+08:00"
  }
}
```

### 4.2 导入初始知识

`POST /api/v1/knowledge/bases/{base_id}/documents`

调用场景：

- 持久型数字人创建成功后，自动导入 `persona` 和 `initial_knowledge`
- 用户补充知识时，后台也可以复用这组接口

请求示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "kb_ingest_avatar_001",
    "timestamp": "2026-03-28T12:00:10+08:00",
    "source": "openavatarchat"
  },
  "payload": {
    "documents": [
      {
        "title": "Avatar Persona",
        "content": "你是一位温和耐心的陪伴型数字人。",
        "source_path": "avatar_avatar_001/persona.md",
        "metadata": {
          "avatar_id": "avatar_001",
          "doc_type": "persona"
        }
      },
      {
        "title": "Initial Knowledge",
        "content": "擅长睡眠支持、压力疏导、情绪陪伴。",
        "source_path": "avatar_avatar_001/initial_knowledge.md",
        "metadata": {
          "avatar_id": "avatar_001",
          "doc_type": "initial_knowledge"
        }
      }
    ]
  },
  "extensions": {}
}
```

响应示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "kb_ingest_avatar_001",
    "status": "ok"
  },
  "payload": {
    "base_id": "kb_7a98fdc254",
    "route": "hybrid",
    "ingested_count": 2,
    "pageindex_cache_count": 2,
    "document_ids": [
      "doc_001",
      "doc_002"
    ]
  }
}
```

### 4.3 获取知识库详情

`GET /api/v1/knowledge/bases/{base_id}`

用途：

- 管理后台查看知识库摘要
- 编辑页校验 `knowledge_base_id` 是否仍存在

响应示例：

```json
{
  "schema_version": "2.0",
  "payload": {
    "base_id": "kb_7a98fdc254",
    "name": "心理陪伴阿姨_knowledge_base",
    "description": "Knowledge base for avatar 心理陪伴阿姨 (avatar_001)",
    "namespace": "avatar_001",
    "route": "hybrid",
    "knowledge_type": "avatar_knowledge",
    "tags": [
      "avatar",
      "knowledge",
      "personalized"
    ],
    "created_at": "2026-03-28T12:00:00+08:00"
  }
}
```

### 4.4 获取知识库状态

`GET /api/v1/knowledge/bases/{base_id}/status`

用途：

- 查看文档是否导入完成
- 渲染知识库状态面板

响应示例：

```json
{
  "schema_version": "2.0",
  "payload": {
    "base_id": "kb_7a98fdc254",
    "status": "ready",
    "document_count": 12,
    "pageindex_cache_count": 12,
    "last_import_job_id": "job_001",
    "updated_at": "2026-03-28T12:12:00+08:00"
  }
}
```

### 4.5 直接导入文档

`POST /api/v1/knowledge/bases/{base_id}/documents`

这个接口既是内部接口，也适合做“知识库编辑页”的直接文本导入能力。

请求示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_ingest_002",
    "user_id": "admin_001",
    "session_id": null,
    "turn_id": null,
    "timestamp": "2026-03-28T12:50:00+08:00",
    "source": "admin"
  },
  "payload": {
    "documents": [
      {
        "title": "睡眠卫生建议",
        "content": "保持规律作息，睡前减少刺激信息。",
        "source_path": "manual/sleep.md",
        "metadata": {
          "category": "sleep"
        }
      }
    ]
  },
  "extensions": {}
}
```

### 4.6 创建批量导入任务

`POST /api/v1/knowledge/import-jobs`

请求示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_import_job_001",
    "user_id": "admin_001",
    "timestamp": "2026-03-28T13:00:00+08:00",
    "source": "admin"
  },
  "payload": {
    "base_id": "kb_7a98fdc254",
    "source_dir": "/data/knowledge",
    "files": [
      "sleep.md",
      "stress.md"
    ],
    "inline": false
  },
  "extensions": {}
}
```

响应示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_import_job_001",
    "status": "ok"
  },
  "payload": {
    "job_id": "job_001",
    "base_id": "kb_7a98fdc254",
    "status": "pending",
    "source_dir": "/data/knowledge",
    "files": [
      "sleep.md",
      "stress.md"
    ],
    "ingested_documents": 0,
    "error_code": null,
    "details": {}
  }
}
```

### 4.7 查询导入任务状态

`GET /api/v1/knowledge/import-jobs/{job_id}`

响应示例：

```json
{
  "schema_version": "2.0",
  "payload": {
    "job_id": "job_001",
    "base_id": "kb_7a98fdc254",
    "status": "completed",
    "source_dir": "/data/knowledge",
    "files": [
      "sleep.md",
      "stress.md"
    ],
    "ingested_documents": 2,
    "error_code": null,
    "details": {}
  }
}
```

### 4.8 统一检索接口

`POST /api/v1/knowledge/query`

用途：

- 聊天过程做召回验证
- 管理后台做知识库检索调试
- 未来可以做“知识搜索”页面

请求示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_query_001",
    "user_id": "admin_001",
    "timestamp": "2026-03-28T13:10:00+08:00",
    "source": "admin"
  },
  "payload": {
    "query": "睡眠和焦虑怎么处理",
    "options": {
      "mode": "auto",
      "knowledge_type": "avatar_knowledge",
      "document_scope": "long_doc",
      "top_k": 5,
      "pageindex_top_k": 3,
      "filters": {
        "base_id": "kb_7a98fdc254",
        "document_id": null,
        "source_path": null,
        "tags": [],
        "session_id": null,
        "user_id": null,
        "memory_type": null
      }
    },
    "debug": {
      "trace": true
    }
  },
  "extensions": {}
}
```

响应示例：

```json
{
  "schema_version": "2.0",
  "meta": {
    "request_id": "req_query_001",
    "status": "ok"
  },
  "payload": {
    "query": "睡眠和焦虑怎么处理",
    "route_used": "hybrid",
    "retrieval_context": {
      "route_used": "hybrid",
      "memory_hits": [],
      "knowledge_hits": [
        {
          "id": "doc_001",
          "score": 0.83,
          "title": "睡眠卫生建议"
        }
      ],
      "pageindex_hits": [],
      "trace": {
        "route_decisions": [
          "pageindex",
          "qdrant"
        ],
        "selected_base": "kb_7a98fdc254"
      },
      "source_breakdown": {
        "memory_hits": 0,
        "knowledge_hits": 1,
        "pageindex_hits": 0
      }
    }
  }
}
```

### 4.9 调试检索接口

仅建议给开发环境或管理员页面：

- `POST /api/v1/knowledge/query/qdrant`
- `POST /api/v1/knowledge/query/milvus`
- `POST /api/v1/knowledge/query/pageindex`

请求体与 `/api/v1/knowledge/query` 一致。

---

## 5. 页面路由与功能设计

这一节给前端做页面拆分、路由设计、接口编排。

### 5.1 路由总览

建议的前端初始路由：

- `/avatars`
- `/avatars/new`
- `/avatars/:avatarId`
- `/avatars/:avatarId/edit`
- `/avatars/:avatarId/chat`
- `/avatars/:avatarId/knowledge`
- `/sessions`
- `/admin/configs`
- `/admin/health`

### 5.2 数字人列表页

路由：`/avatars`

页面目标：

- 展示所有数字人卡片
- 支持搜索、查看详情、创建新数字人、删除数字人

页面模块：

- 顶部状态条：管理服务健康状态
- 数字人卡片区
- 创建按钮
- 删除确认弹窗

进入页面时调用：

1. `GET /health`
2. `GET /api/avatars/`

卡片上的按钮与跳转：

- 点击卡片主体 -> 进入 `/avatars/:avatarId`
- 点击“开始会话” -> 进入 `/avatars/:avatarId/chat`
- 点击“编辑” -> 进入 `/avatars/:avatarId/edit`
- 点击“知识库” -> 进入 `/avatars/:avatarId/knowledge`
- 点击“删除” -> 调 `DELETE /api/avatars/{avatar_id}` 后刷新列表

### 5.3 新建数字人页

路由：`/avatars/new`

页面目标：

- 创建一个新的数字人

页面模块：

- 基础信息表单：名称、人设、会话类型
- 配置选择区：基础配置、音色、LLM 类型
- 知识初始化区：初始知识
- 头像上传区
- 提交按钮

进入页面时调用：

1. `GET /api/avatars/configs/base`

页面行为与接口：

- 选择基础配置 -> 使用 `default_voice` 自动回填 `tts_voice`
- 提交表单 -> `POST /api/avatars/`
- 创建成功 -> 跳转 `/avatars/:avatarId`

建议字段分组：

- 基础资料：`name`、`persona`
- 会话模式：`session_type`
- 运行配置：`base_config`、`tts_voice`、`llm_type`
- 知识接入：`rag_api_url`、`initial_knowledge`
- 形象资源：`avatar_image`

### 5.4 数字人详情页

路由：`/avatars/:avatarId`

页面目标：

- 展示数字人的完整配置
- 给用户一个“进入即检查”的状态看板
- 提供开始会话、编辑、查看知识库三个主入口

页面模块：

- 头像与基础信息区
- 系统状态面板
- 当前可用能力说明
- 操作区：开始会话、编辑、查看知识库

进入页面时调用：

1. `GET /health`
2. `GET /api/v1/health/ready`
3. `GET /api/avatars/{avatar_id}`
4. 可选：`GET /api/avatars/configs/base`

状态面板建议展示：

- 管理服务状态
- RAG 服务总状态
- Redis 状态
- Qdrant 状态
- DeepSeek 状态
- 当前数字人是否有 `knowledge_base_id`
- 当前数字人的 `session_type`
- 当前数字人的 `llm_type`

按钮与跳转：

- 点击“开始会话” -> `/avatars/:avatarId/chat`
- 点击“编辑配置” -> `/avatars/:avatarId/edit`
- 点击“知识库管理” -> `/avatars/:avatarId/knowledge`

### 5.5 数字人编辑页

路由：`/avatars/:avatarId/edit`

页面目标：

- 编辑数字人配置
- 补充或更新初始知识

进入页面时调用：

1. `GET /api/avatars/{avatar_id}`
2. `GET /api/avatars/configs/base`

提交时调用：

- `PUT /api/avatars/{avatar_id}`

建议交互：

- 保存成功后停留当前页并提示成功
- 提供“保存并返回详情”按钮，跳转 `/avatars/:avatarId`

### 5.6 聊天页

路由：`/avatars/:avatarId/chat`

页面目标：

- 用户与数字人进行一次实时或半实时对话
- 页面内完成设备检查、会话启动、消息收发、会话结束

页面模块：

- 顶部状态栏：数字人名、依赖状态、会话状态
- 左侧或顶部设备面板：摄像头、麦克风选择
- 中间对话区：消息列表
- 右侧辅助信息区：情绪状态、阶段、调试信息
- 底部输入区：文本输入、开始录音、结束会话

进入页面时的推荐顺序：

1. `GET /health`
2. `GET /api/v1/health/ready`
3. `GET /api/avatars/{avatar_id}`
4. 前端本地调用 `navigator.mediaDevices.enumerateDevices()`
5. `POST /api/sessions/` 创建运行会话
6. `POST /api/v1/sessions` 创建聊天会话

聊天页内接口映射：

- 开始聊天：`POST /api/sessions/` + `POST /api/v1/sessions`
- 发送文本：`POST /api/v1/sessions/{session_id}/turns`
- 暂停运行：`PUT /api/sessions/{session_id}/status?status=paused`
- 恢复运行：`PUT /api/sessions/{session_id}/status?status=active`
- 结束聊天：`POST /api/v1/sessions/{session_id}/end`
- 结束运行：`PUT /api/sessions/{session_id}/status?status=ended`
- 离开页面时清理：可选 `DELETE /api/sessions/{session_id}`

聊天页建议展示的字段：

- AI 回复正文：`payload.output_a.response.reply_text`
- 推荐追问：`payload.output_a.response.follow_up_question`
- 当前阶段：`payload.dialog_state.stage`
- 当前情绪：`payload.current_psych_state.emotion.dominant`
- 调试模式下展示：`payload.retrieval_context`

### 5.7 知识库页

路由：`/avatars/:avatarId/knowledge`

页面目标：

- 查看该数字人的知识库是否存在
- 查看知识库状态
- 手动补充知识文档
- 调试检索结果

进入页面时调用：

1. `GET /api/avatars/{avatar_id}`
2. 如果有 `knowledge_base_id`，再调 `GET /api/v1/knowledge/bases/{base_id}`
3. `GET /api/v1/knowledge/bases/{base_id}/status`

页面模块：

- 知识库摘要卡
- 导入文档面板
- 检索测试面板
- 导入任务状态列表

页面行为与接口：

- 手动新增一段知识 -> `POST /api/v1/knowledge/bases/{base_id}/documents`
- 批量导入知识 -> `POST /api/v1/knowledge/import-jobs`
- 查询导入进度 -> `GET /api/v1/knowledge/import-jobs/{job_id}`
- 搜索知识命中 -> `POST /api/v1/knowledge/query`

### 5.8 运行会话列表页

路由：`/sessions`

页面目标：

- 查看当前所有运行会话
- 做恢复、暂停、结束、删除操作

进入页面时调用：

1. `GET /api/sessions/`

表格建议字段：

- `id`
- `avatar_id`
- `session_name`
- `status`
- `created_at`
- `updated_at`

操作按钮：

- 暂停 -> `PUT /api/sessions/{session_id}/status?status=paused`
- 恢复 -> `PUT /api/sessions/{session_id}/status?status=active`
- 结束 -> `PUT /api/sessions/{session_id}/status?status=ended`
- 删除 -> `DELETE /api/sessions/{session_id}`

### 5.9 配置中心页

路由：`/admin/configs`

页面目标：

- 管理公共配置模板
- 给运营或管理员维护预设配置

进入页面时调用：

1. `GET /api/configs/`

页面行为与接口：

- 新建配置 -> `POST /api/configs/`
- 编辑配置 -> `PUT /api/configs/{config_id}`
- 删除配置 -> `DELETE /api/configs/{config_id}`
- 查看配置详情 -> `GET /api/configs/{config_id}`

### 5.10 系统状态页

路由：`/admin/health`

页面目标：

- 集中展示两套服务是否健康
- 供排查联调问题时使用

进入页面时调用：

1. `GET /health`
2. `GET /api/v1/health/ready`

页面建议模块：

- 管理服务状态卡
- RAG 服务状态卡
- 依赖服务状态卡：Redis、DeepSeek、Qdrant、LangSmith
- 最近错误提示区

---

## 6. 典型页面流转

### 6.1 从首页到聊天页

1. 用户打开 `/avatars`
2. 前端调用 `GET /api/avatars/`
3. 用户点击某张卡片
4. 跳转 `/avatars/:avatarId`
5. 前端调用 `GET /api/avatars/{avatar_id}` 和 `GET /api/v1/health/ready`
6. 用户点击“开始会话”
7. 跳转 `/avatars/:avatarId/chat`
8. 前端先创建运行会话，再创建聊天会话
9. 用户开始发送消息，循环调用 `/api/v1/sessions/{session_id}/turns`

### 6.2 从详情页到知识库页

1. 用户在 `/avatars/:avatarId` 查看数字人详情
2. 用户点击“知识库管理”
3. 跳转 `/avatars/:avatarId/knowledge`
4. 前端先查数字人详情拿 `knowledge_base_id`
5. 再查知识库详情和知识库状态
6. 用户可以新增知识、执行检索测试、查看导入状态

### 6.3 创建数字人后回到详情页

1. 用户在 `/avatars/new` 填表
2. 前端调用 `POST /api/avatars/`
3. 后端若为持久型数字人，会自动创建知识库并导入 persona/initial knowledge
4. 前端创建成功后跳转 `/avatars/:avatarId`
5. 页面加载详情和就绪状态

---

## 7. 前端实现注意点

- `/api/...` 和 `/api/v1/...` 是两套服务，不要在请求封装里混成同一个 base path
- 创建数字人接口是 `multipart/form-data`，不是 JSON
- 聊天页建议同时维护两个 session id：
  - 运行会话 `session_id`，来自 `/api/sessions/`
  - 聊天会话 `session_id`，来自 `/api/v1/sessions`
- 摄像头和麦克风枚举应由前端浏览器自己完成，不依赖后端接口
- 普通用户页只需要消费 `reply_text`、`follow_up_question`、`dialog_state` 等稳定字段
- `retrieval_context.trace` 适合开发态展示，不建议默认暴露给普通用户
- 删除数字人时，不要默认认为远端知识库已经被物理删除

---

## 8. 最小可行前端接入顺序

建议按下面顺序开始重构：

1. 完成 `/avatars` 列表页
2. 完成 `/avatars/new` 创建页
3. 完成 `/avatars/:avatarId` 详情页和状态面板
4. 完成 `/avatars/:avatarId/chat` 聊天页
5. 完成 `/avatars/:avatarId/knowledge` 知识库页
6. 最后再做 `/sessions` 和 `/admin/*` 管理页面





