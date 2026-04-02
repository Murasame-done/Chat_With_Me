import asyncio
import json
import time
from typing import Dict, Any, List, Optional, AsyncIterator, cast
import aiohttp
from loguru import logger

from chat_engine.common.handler_base import HandlerBase, HandlerBaseInfo, HandlerDataInfo, HandlerDetail
from chat_engine.data_models.chat_data_type import ChatDataType
from chat_engine.contexts.handler_context import HandlerContext
from chat_engine.contexts.session_context import SessionContext
from chat_engine.data_models.chat_engine_config_data import ChatEngineConfigModel, HandlerBaseConfigModel
from chat_engine.data_models.chat_data.chat_data_model import ChatData
from chat_engine.data_models.runtime_data.data_bundle import DataBundle, DataBundleDefinition, DataBundleEntry


class RagAvatarLLMConfigModel(HandlerBaseConfigModel):
    """RAG Avatar LLM Handler 配置模型"""
    rag_api_url: Optional[str] = None
    rag_api_key: Optional[str] = None
    default_avatar_id: Optional[str] = None
    enable_media_input: bool = True
    system_prompt: Optional[str] = ""
    max_tokens: int = 2048
    temperature: float = 0.7
    top_p: float = 0.9


class RagAvatarContext(HandlerContext):
    def __init__(self, session_id: str):
        super().__init__(session_id)
        self.config = None
        self.rag_api_url = None
        self.rag_api_key = None
        self.default_avatar_id = None
        self.enable_media_input = True
        self.system_prompt = ""
        self.max_tokens = 2048
        self.temperature = 0.7
        self.top_p = 0.9
        # 用于维护对话历史
        self.session_history = []
        # 用于存储记忆数据
        self.memory_data = {}


class LlmHandlerRagAvatar(HandlerBase):

    def __init__(self):
        super().__init__()
        self.rag_api_url = None
        self.rag_api_key = None
        self.default_avatar_id = None
        self.enable_media_input = True
        self.system_prompt = ""
        self.max_tokens = 2048
        self.temperature = 0.7
        self.top_p = 0.9

    def get_handler_info(self) -> HandlerBaseInfo:
        return HandlerBaseInfo(
            name="RagAvatarLLM",
            description="RAG增强的数字人LLM处理器，支持专属知识库和记忆功能",
            version="1.0.0",
            config_model=RagAvatarLLMConfigModel,
            load_priority=50
        )

    def load(self, engine_config: ChatEngineConfigModel, handler_config: Optional[HandlerBaseConfigModel] = None):
        """加载处理器"""
        logger.info(f"Loading RagAvatarLLM Handler with config: {handler_config}")
        if isinstance(handler_config, RagAvatarLLMConfigModel):
            self.rag_api_url = handler_config.rag_api_url
            self.rag_api_key = handler_config.rag_api_key
            self.default_avatar_id = handler_config.default_avatar_id
            self.enable_media_input = handler_config.enable_media_input
            self.system_prompt = handler_config.system_prompt
            self.max_tokens = handler_config.max_tokens
            self.temperature = handler_config.temperature
            self.top_p = handler_config.top_p
        else:
            logger.warning("Invalid config model provided to RagAvatarLLM Handler")

        if not self.rag_api_url:
            logger.warning("RAG API URL not provided, RagAvatarLLM will not function properly")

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
        if not isinstance(handler_config, RagAvatarLLMConfigModel):
            handler_config = RagAvatarLLMConfigModel()
        context = RagAvatarContext(session_context.session_info.session_id)
        context.config = handler_config
        context.rag_api_url = handler_config.rag_api_url
        context.rag_api_key = handler_config.rag_api_key
        context.default_avatar_id = handler_config.default_avatar_id
        context.enable_media_input = handler_config.enable_media_input
        context.system_prompt = handler_config.system_prompt
        context.max_tokens = handler_config.max_tokens
        context.temperature = handler_config.temperature
        context.top_p = handler_config.top_p
        return context

    def start_context(self, session_context: SessionContext, handler_context: HandlerContext):
        pass

    def handle(self, context: HandlerContext, inputs: ChatData,
               output_definitions: Dict[ChatDataType, HandlerDataInfo]):
        context = cast(RagAvatarContext, context)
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
            # 异步查询RAG系统
            try:
                # 使用协程来执行异步操作
                async def query_async():
                    return await self._query_rag_system_sync(
                        input_text, context.default_avatar_id, context.rag_api_url, context.rag_api_key,
                        context.system_prompt, context.max_tokens, context.temperature, context.top_p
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
                logger.error(f"Error querying RAG system: {e}")
                error_text = "抱歉，我在处理您的请求时遇到了一些问题。"
                output = DataBundle(output_definition)
                output.set_main_data(error_text)
                output.add_meta("avatar_text_end", True)
                yield output

    async def _query_rag_system_sync(self, query: str, avatar_id: str, api_url: str, api_key: str, 
                                 system_prompt: str, max_tokens: int, temperature: float, top_p: float) -> str:
        """同步查询RAG系统"""
        if not api_url:
            logger.warning("RAG API URL not configured, returning placeholder response")
            return "我是您的专属数字人助手，但当前未连接到知识库。"

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}" if api_key else ""
        }

        # 构建消息历史 - 这里我们简化处理，不使用持久的历史记录
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        # 添加当前查询
        messages.append({"role": "user", "content": query})

        payload = {
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "avatar_id": avatar_id,
            "query_type": "text_query"
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{api_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        response_text = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                        
                        logger.info(f"RAG query successful: {query[:50]}...")
                        return response_text
                    else:
                        error_detail = await response.text()
                        logger.error(f"RAG API request failed with status {response.status}: {error_detail}")
                        return "抱歉，我在查询知识库时遇到了问题，请稍后再试。"
        except asyncio.TimeoutError:
            logger.error("RAG API request timed out")
            return "抱歉，查询超时，请稍后再试。"
        except Exception as e:
            logger.error(f"Error querying RAG system: {e}")
            return "抱歉，我在查询知识库时遇到了技术问题。"

    def destroy_context(self, context: HandlerContext):
        pass

    def destroy(self):
        """销毁处理器"""
        logger.info("Destroying RagAvatarLLM Handler")
        # 清理资源
        super().destroy()
        """销毁处理器"""
        logger.info("Destroying RagAvatarLLM Handler")
        # 清理资源
        self.session_history.clear()
        self.memory_data.clear()
        super().destroy()
