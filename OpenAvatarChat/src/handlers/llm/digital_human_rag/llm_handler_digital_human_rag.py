# src/handlers/llm/digital_human_rag/llm_handler_digital_human_rag.py
import asyncio
import aiohttp
import json
from typing import Any, Dict, List, Optional, Union, cast
from loguru import logger

from chat_engine.common.handler_base import HandlerBase, HandlerBaseInfo, HandlerDataInfo, HandlerDetail
from chat_engine.data_models.chat_data_type import ChatDataType
from chat_engine.contexts.handler_context import HandlerContext
from chat_engine.contexts.session_context import SessionContext
from chat_engine.data_models.chat_engine_config_data import ChatEngineConfigModel, HandlerBaseConfigModel
from chat_engine.data_models.chat_data.chat_data_model import ChatData
from chat_engine.data_models.runtime_data.data_bundle import DataBundle, DataBundleDefinition, DataBundleEntry


class DigitalHumanRAGConfigModel(HandlerBaseConfigModel):
    """Digital Human RAG配置模型"""
    digital_human_rag_api_url: str = "http://localhost:8000"
    digital_human_rag_api_key: Optional[str] = None
    default_avatar_id: Optional[str] = None
    default_user_id: Optional[str] = "default_user"
    enable_media_input: bool = True
    system_prompt: str = ""
    max_tokens: int = 2048
    temperature: float = 0.7
    top_p: float = 0.9
    session_ttl: int = 3600


class DigitalHumanRAGContext(HandlerContext):
    def __init__(self, session_id: str):
        super().__init__(session_id)
        self.config = None
        self.digital_human_rag_api_url = None
        self.digital_human_rag_api_key = None
        self.default_avatar_id = None
        self.default_user_id = "default_user"
        self.enable_media_input = True
        self.system_prompt = ""
        self.max_tokens = 2048
        self.temperature = 0.7
        self.top_p = 0.9
        self.session_ttl = 3600
        
        # 会话管理
        self.active_sessions = {}
        
        # 用于维护对话历史
        self.session_history = {}
        
        # 用于存储记忆数据
        self.memory_data = {}


class LlmHandlerDigitalHumanRAG(HandlerBase):
    def __init__(self):
        super().__init__()
        self.digital_human_rag_api_url = None
        self.digital_human_rag_api_key = None
        self.default_avatar_id = None
        self.default_user_id = "default_user"
        self.enable_media_input = True
        self.system_prompt = ""
        self.max_tokens = 2048
        self.temperature = 0.7
        self.top_p = 0.9
        self.session_ttl = 3600

    def get_handler_info(self) -> HandlerBaseInfo:
        return HandlerBaseInfo(
            name="DigitalHumanRAG",
            config_model=DigitalHumanRAGConfigModel,
            load_priority=50
        )

    def load(self, engine_config: ChatEngineConfigModel, handler_config: Optional[HandlerBaseConfigModel] = None):
        """加载处理器"""
        logger.info(f"Loading DigitalHumanRAG Handler with config: {handler_config}")
        if isinstance(handler_config, DigitalHumanRAGConfigModel):
            self.digital_human_rag_api_url = handler_config.digital_human_rag_api_url
            self.digital_human_rag_api_key = handler_config.digital_human_rag_api_key
            self.default_avatar_id = handler_config.default_avatar_id
            self.default_user_id = handler_config.default_user_id
            self.enable_media_input = handler_config.enable_media_input
            self.system_prompt = handler_config.system_prompt
            self.max_tokens = handler_config.max_tokens
            self.temperature = handler_config.temperature
            self.top_p = handler_config.top_p
            self.session_ttl = handler_config.session_ttl
        else:
            logger.warning("Invalid config model provided to DigitalHumanRAG Handler")

        if not self.digital_human_rag_api_url:
            logger.warning("Digital Human RAG API URL not provided, DigitalHumanRAG will not function properly")

        super().load(engine_config, handler_config)

    def get_handler_detail(self, session_context: SessionContext,
                           context: HandlerContext) -> HandlerDetail:
        definition = DataBundleDefinition()
        definition.add_entry(DataBundleEntry.create_text_entry("avatar_text"))
        inputs = {
            ChatDataType.HUMAN_TEXT: HandlerDataInfo(
                type=ChatDataType.HUMAN_TEXT,
            ),
            ChatDataType.HUMAN_AUDIO: HandlerDataInfo(
                type=ChatDataType.HUMAN_AUDIO,
            ),
            ChatDataType.CAMERA_VIDEO: HandlerDataInfo(
                type=ChatDataType.CAMERA_VIDEO,
            ),
        }
        outputs = {
            ChatDataType.AVATAR_TEXT: HandlerDataInfo(
                type=ChatDataType.AVATAR_TEXT,
                definition=definition,
            )
        }
        return HandlerDetail(
            inputs=inputs, outputs=outputs,
        )

    def create_context(self, session_context: SessionContext, handler_config=None):
        if not isinstance(handler_config, DigitalHumanRAGConfigModel):
            handler_config = DigitalHumanRAGConfigModel()
        context = DigitalHumanRAGContext(session_context.session_info.session_id)
        context.config = handler_config
        context.digital_human_rag_api_url = handler_config.digital_human_rag_api_url
        context.digital_human_rag_api_key = handler_config.digital_human_rag_api_key
        context.default_avatar_id = handler_config.default_avatar_id
        context.default_user_id = handler_config.default_user_id
        context.enable_media_input = handler_config.enable_media_input
        context.system_prompt = handler_config.system_prompt
        context.max_tokens = handler_config.max_tokens
        context.temperature = handler_config.temperature
        context.top_p = handler_config.top_p
        context.session_ttl = handler_config.session_ttl
        return context

    def start_context(self, session_context: SessionContext, handler_context: HandlerContext):
        pass

    def handle(self, context: HandlerContext, inputs: ChatData,
               output_definitions: Dict[ChatDataType, HandlerDataInfo]):
        context = cast(DigitalHumanRAGContext, context)
        output_definition = output_definitions.get(ChatDataType.AVATAR_TEXT).definition
        
        # 根据输入类型进行处理
        input_text = None
        input_audio = None
        input_image = None
        
        if inputs.type == ChatDataType.HUMAN_TEXT:
            input_text = inputs.data.get_main_data()
        elif inputs.type == ChatDataType.HUMAN_AUDIO:
            input_audio = inputs.data.get_main_data()
        elif inputs.type == ChatDataType.CAMERA_VIDEO:
            input_image = inputs.data.get_main_data()
        else:
            return

        if input_text is not None:
            # 异步查询Digital Human RAG系统
            try:
                # 使用协程来执行异步操作
                async def query_async():
                    return await self._query_digital_human_rag_sync(
                        input_text, context.default_avatar_id, context.default_user_id,
                        context.digital_human_rag_api_url, context.digital_human_rag_api_key
                    )
                
                # 由于handle方法不是异步的，我们需要使用同步方式执行
                import concurrent.futures
                import threading
                import asyncio
                
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                try:
                    response_text = loop.run_until_complete(query_async())
                finally:
                    loop.close()
                
                output = DataBundle(output_definition)
                output.set_main_data(response_text)
                output.add_meta("avatar_text_end", True)
                yield output
            except Exception as e:
                logger.error(f"Error querying Digital Human RAG: {e}")
                error_text = "抱歉，我在处理您的请求时遇到了一些问题。"
                output = DataBundle(output_definition)
                output.set_main_data(error_text)
                output.add_meta("avatar_text_end", True)
                yield output

    def destroy_context(self, context: HandlerContext):
        pass

    async def _query_digital_human_rag_sync(self, query: str, avatar_id: str, user_id: str, api_url: str, api_key: str) -> str:
        """同步查询Digital Human RAG系统"""
        if not api_url:
            logger.warning("Digital Human RAG API URL not configured, returning placeholder response")
            return "我是您的专属数字人助手，但当前未连接到知识库。"

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}" if api_key else ""
        }

        # 创建会话
        session_payload = {
            "meta": {
                "request_id": f"req_{user_id}_{int(asyncio.get_event_loop().time())}",
                "timestamp": asyncio.get_event_loop().time(),
                "source": "openavatarchat"
            },
            "payload": {
                "user_id": user_id,
                "avatar_id": avatar_id,
                "profile_seed": {}
            }
        }
        
        async with aiohttp.ClientSession() as session:
            # 创建会话
            async with session.post(
                f"{api_url}/api/sessions",
                headers=headers,
                json=session_payload,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as session_resp:
                if session_resp.status != 200:
                    logger.error(f"Failed to create session: {session_resp.status}")
                    return "抱歉，无法建立会话。"
                session_data = await session_resp.json()
                session_id = session_data.get("payload", {}).get("session_id")
                
                if not session_id:
                    logger.error("Failed to get session ID")
                    return "抱歉，无法建立会话。"
                
                # 查询会话
                query_payload = {
                    "meta": {
                        "request_id": f"turn_req_{session_id}_{int(asyncio.get_event_loop().time())}",
                        "user_id": user_id,
                        "session_id": session_id,
                        "timestamp": asyncio.get_event_loop().time(),
                        "source": "openavatarchat"
                    },
                    "payload": {
                        "input_type": "text",
                        "text_input": query,
                        "client_state": {},
                    }
                }
                
                # 如果设置了头像ID，将其作为知识库过滤器
                if avatar_id:
                    if "options" not in query_payload["payload"]:
                        query_payload["payload"]["options"] = {
                            "filters": {
                                "base_id": f"kb_{avatar_id[:10]}"  # 使用头像ID的前10位作为知识库ID
                            }
                        }
                    else:
                        if "filters" not in query_payload["payload"]["options"]:
                            query_payload["payload"]["options"]["filters"] = {}
                        query_payload["payload"]["options"]["filters"]["base_id"] = f"kb_{avatar_id[:10]}"
                
                async with session.post(
                    f"{api_url}/api/sessions/{session_id}/turns",
                    headers=headers,
                    json=query_payload,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        # 从Digital Human RAG的响应中提取回复文本
                        output_b = result.get("payload", {}).get("output_b", {})
                        response_text = output_b.get("dialog_state", {}).get("response", "")
                        
                        # 如果没有找到预期的响应字段，尝试其他可能的位置
                        if not response_text:
                            # 尝试从output_a中获取
                            output_a = result.get("payload", {}).get("output_a", {})
                            response_text = output_a.get("final_response", "") or output_a.get("final_output", "")
                            
                        if not response_text:
                            # 尝试从retrieval_context获取
                            retrieval_context = result.get("payload", {}).get("retrieval_context", {})
                            response_text = retrieval_context.get("answer", "")
                            
                        if not response_text:
                            # 尝试直接从response获取
                            response_text = str(result)[:500]  # 限制长度
                        
                        # 结束会话
                        end_payload = {
                            "meta": {
                                "request_id": f"end_req_{session_id}_{int(asyncio.get_event_loop().time())}",
                                "timestamp": asyncio.get_event_loop().time(),
                                "source": "openavatarchat"
                            },
                            "payload": {
                                "save_history": True
                            }
                        }
                        
                        try:
                            async with session.post(
                                f"{api_url}/api/sessions/{session_id}/end",
                                headers=headers,
                                json=end_payload,
                                timeout=aiohttp.ClientTimeout(total=10)
                            ) as end_resp:
                                if end_resp.status != 200:
                                    logger.warning(f"Failed to end session: {end_resp.status}")
                        except Exception as e:
                            logger.error(f"Error ending session: {e}")
                        
                        logger.info(f"Digital Human RAG query successful: {query[:50]}...")
                        return response_text
                    else:
                        error_detail = await response.text()
                        logger.error(f"Digital Human RAG API request failed with status {response.status}: {error_detail}")
                        return "抱歉，我在查询知识库时遇到了问题，请稍后再试。"

    def destroy(self):
        """销毁处理器"""
        logger.info("Destroying Digital Human RAG LLM Handler")
        super().destroy()
