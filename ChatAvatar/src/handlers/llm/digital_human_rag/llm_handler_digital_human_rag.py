import time
from typing import Any, Dict, Optional, cast

from loguru import logger
import requests

from chat_engine.common.handler_base import HandlerBase, HandlerBaseInfo, HandlerDataInfo, HandlerDetail
from chat_engine.contexts.handler_context import HandlerContext
from chat_engine.contexts.session_context import SessionContext
from chat_engine.data_models.chat_data.chat_data_model import ChatData
from chat_engine.data_models.chat_data_type import ChatDataType
from chat_engine.data_models.chat_engine_config_data import ChatEngineConfigModel, HandlerBaseConfigModel
from chat_engine.data_models.runtime_data.data_bundle import DataBundle, DataBundleDefinition, DataBundleEntry


class DigitalHumanRAGConfigModel(HandlerBaseConfigModel):
    digital_human_rag_api_url: str = "http://127.0.0.1:9000"
    digital_human_rag_api_key: Optional[str] = None
    default_avatar_id: Optional[str] = None
    default_user_id: Optional[str] = "default_user"
    knowledge_base_id: Optional[str] = None
    enable_media_input: bool = True
    system_prompt: str = ""
    max_tokens: int = 2048
    temperature: float = 0.7
    top_p: float = 0.9
    session_ttl: int = 3600


class DigitalHumanRAGContext(HandlerContext):
    def __init__(self, session_id: str):
        super().__init__(session_id)
        self.digital_human_rag_api_url = "http://127.0.0.1:9000"
        self.digital_human_rag_api_key = None
        self.default_avatar_id = None
        self.default_user_id = "default_user"
        self.knowledge_base_id = None
        self.enable_media_input = True
        self.system_prompt = ""
        self.max_tokens = 2048
        self.temperature = 0.7
        self.top_p = 0.9
        self.session_ttl = 3600
        self.http_session: Optional[requests.Session] = None
        self.rag_session_id: Optional[str] = None


class LlmHandlerDigitalHumanRAG(HandlerBase):
    def __init__(self):
        super().__init__()
        self.digital_human_rag_api_url = "http://127.0.0.1:9000"
        self.digital_human_rag_api_key = None
        self.default_avatar_id = None
        self.default_user_id = "default_user"
        self.knowledge_base_id = None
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
            load_priority=50,
        )

    def load(self, engine_config: ChatEngineConfigModel, handler_config: Optional[HandlerBaseConfigModel] = None):
        logger.info(f"Loading DigitalHumanRAG Handler with config: {handler_config}")
        if isinstance(handler_config, DigitalHumanRAGConfigModel):
            self.digital_human_rag_api_url = handler_config.digital_human_rag_api_url
            self.digital_human_rag_api_key = handler_config.digital_human_rag_api_key
            self.default_avatar_id = handler_config.default_avatar_id
            self.default_user_id = handler_config.default_user_id
            self.knowledge_base_id = handler_config.knowledge_base_id
            self.enable_media_input = handler_config.enable_media_input
            self.system_prompt = handler_config.system_prompt
            self.max_tokens = handler_config.max_tokens
            self.temperature = handler_config.temperature
            self.top_p = handler_config.top_p
            self.session_ttl = handler_config.session_ttl
        super().load(engine_config, handler_config)

    def get_handler_detail(self, session_context: SessionContext, context: HandlerContext) -> HandlerDetail:
        definition = DataBundleDefinition()
        definition.add_entry(DataBundleEntry.create_text_entry("avatar_text"))
        inputs = {
            ChatDataType.HUMAN_TEXT: HandlerDataInfo(type=ChatDataType.HUMAN_TEXT),
            ChatDataType.HUMAN_AUDIO: HandlerDataInfo(type=ChatDataType.HUMAN_AUDIO),
            ChatDataType.CAMERA_VIDEO: HandlerDataInfo(type=ChatDataType.CAMERA_VIDEO),
        }
        outputs = {
            ChatDataType.AVATAR_TEXT: HandlerDataInfo(type=ChatDataType.AVATAR_TEXT, definition=definition)
        }
        return HandlerDetail(inputs=inputs, outputs=outputs)

    def create_context(self, session_context: SessionContext, handler_config=None):
        if not isinstance(handler_config, DigitalHumanRAGConfigModel):
            handler_config = DigitalHumanRAGConfigModel()
        context = DigitalHumanRAGContext(session_context.session_info.session_id)
        context.digital_human_rag_api_url = handler_config.digital_human_rag_api_url
        context.digital_human_rag_api_key = handler_config.digital_human_rag_api_key
        context.default_avatar_id = handler_config.default_avatar_id
        context.default_user_id = handler_config.default_user_id
        context.knowledge_base_id = handler_config.knowledge_base_id
        context.enable_media_input = handler_config.enable_media_input
        context.system_prompt = handler_config.system_prompt
        context.max_tokens = handler_config.max_tokens
        context.temperature = handler_config.temperature
        context.top_p = handler_config.top_p
        context.session_ttl = handler_config.session_ttl
        return context

    def start_context(self, session_context: SessionContext, handler_context: HandlerContext):
        rag_context = cast(DigitalHumanRAGContext, handler_context)
        if rag_context.http_session is None:
            rag_context.http_session = requests.Session()
        return None

    def handle(self, context: HandlerContext, inputs: ChatData, output_definitions: Dict[ChatDataType, HandlerDataInfo]):
        rag_context = cast(DigitalHumanRAGContext, context)
        output_definition = output_definitions.get(ChatDataType.AVATAR_TEXT).definition
        if inputs.type != ChatDataType.HUMAN_TEXT:
            return
        input_text = inputs.data.get_main_data()
        if input_text is None:
            return
        turn_started_at = time.perf_counter()
        try:
            response_text = self._query_digital_human_rag_sync(
                context=rag_context,
                query=input_text,
                avatar_id=rag_context.default_avatar_id,
                user_id=rag_context.default_user_id,
                api_url=rag_context.digital_human_rag_api_url,
                api_key=rag_context.digital_human_rag_api_key,
                knowledge_base_id=rag_context.knowledge_base_id,
            )
        except Exception as exc:
            logger.error(f"Error querying Digital Human RAG: {exc}")
            response_text = "抱歉，我在处理您的请求时遇到了一些问题。"
        logger.info(
            f"Digital Human RAG handled turn for session={rag_context.session_id} in "
            f"{(time.perf_counter() - turn_started_at) * 1000:.1f} ms"
        )

        output = DataBundle(output_definition)
        output.set_main_data(response_text)
        output.add_meta("avatar_text_end", True)
        yield output

    def _candidate_api_bases(self, api_url: str) -> list[str]:
        clean = api_url.rstrip("/")
        if clean.endswith("/api/v1") or clean.endswith("/api"):
            return [clean]
        return [f"{clean}/api/v1", f"{clean}/api"]

    def _post_json(
        self,
        session: requests.Session,
        api_url: str,
        path: str,
        headers: Dict[str, str],
        payload: Dict[str, Any],
        timeout_total: int,
    ):
        last_error = None
        for base in self._candidate_api_bases(api_url):
            url = f"{base}/{path.lstrip('/')}"
            try:
                response = session.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=timeout_total,
                )
                status = response.status_code
                text = response.text
                if status != 404:
                    data = None
                    try:
                        data = response.json()
                    except Exception:
                        data = None
                    return status, text, data
            except Exception as exc:
                last_error = exc
                logger.warning(f"Digital Human RAG request failed for {url}: {exc}")
        if last_error:
            raise last_error
        return 404, "", None

    def _create_rag_session(
        self,
        context: DigitalHumanRAGContext,
        user_id: str,
        avatar_id: Optional[str],
        api_url: str,
        api_key: Optional[str],
    ) -> Optional[str]:
        http_session = context.http_session or requests.Session()
        context.http_session = http_session
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        now_ts = int(time.time())
        session_payload = {
            "schema_version": "2.0",
            "meta": {
                "request_id": f"req_{user_id}_{now_ts}",
                "user_id": user_id,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(now_ts)),
                "source": "openavatarchat",
            },
            "payload": {
                "user_id": user_id,
                "avatar_id": avatar_id,
                "profile_seed": {},
            },
            "extensions": {},
        }
        create_started_at = time.perf_counter()
        status, text, data = self._post_json(http_session, api_url, "sessions", headers, session_payload, 30)
        logger.info(
            f"Digital Human RAG create session finished in {(time.perf_counter() - create_started_at) * 1000:.1f} ms"
        )
        if status != 200 or not data:
            logger.error(f"Failed to create Digital Human RAG session: {status} {text}")
            return None
        session_id = data.get("payload", {}).get("session_id")
        if not session_id:
            logger.error("Digital Human RAG session response missing session_id")
            return None
        context.rag_session_id = session_id
        return session_id

    def _end_rag_session(self, context: DigitalHumanRAGContext):
        if context.http_session is None or not context.rag_session_id:
            return
        headers = {"Content-Type": "application/json"}
        if context.digital_human_rag_api_key:
            headers["Authorization"] = f"Bearer {context.digital_human_rag_api_key}"
        now_ts = int(time.time())
        end_payload = {
            "schema_version": "2.0",
            "meta": {
                "request_id": f"end_{context.rag_session_id}_{now_ts}",
                "user_id": context.default_user_id,
                "session_id": context.rag_session_id,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(now_ts)),
                "source": "openavatarchat",
            },
            "payload": {"save_history": True},
            "extensions": {},
        }
        session_id = context.rag_session_id
        try:
            self._post_json(
                context.http_session,
                context.digital_human_rag_api_url,
                f"sessions/{session_id}/end",
                headers,
                end_payload,
                10,
            )
        except Exception as exc:
            logger.warning(f"Failed to end Digital Human RAG session {session_id}: {exc}")
        finally:
            context.rag_session_id = None

    def _extract_response_text(self, data: Dict[str, Any]) -> str:
        payload = data.get("payload", {})
        output_b = payload.get("output_b", {})
        output_a = payload.get("output_a", {})
        retrieval_context = payload.get("retrieval_context", {})
        response = output_a.get("response", {}) if isinstance(output_a, dict) else {}
        response_text = response.get("reply_text", "")
        follow_up_question = response.get("follow_up_question", "")
        if response_text and follow_up_question and follow_up_question not in response_text:
            response_text = f"{response_text} {follow_up_question}".strip()
        if not response_text:
            response_text = (
                output_b.get("dialog_state", {}).get("response", "")
                or output_a.get("final_response", "")
                or output_a.get("final_output", "")
            )
        if not response_text:
            response_text = retrieval_context.get("answer", "")
        if not response_text:
            response_text = "抱歉，我暂时无法从知识库生成回答。"
        return response_text

    def _query_digital_human_rag_sync(
        self,
        context: DigitalHumanRAGContext,
        query: str,
        avatar_id: Optional[str],
        user_id: str,
        api_url: str,
        api_key: Optional[str],
        knowledge_base_id: Optional[str] = None,
    ) -> str:
        if not api_url:
            logger.warning("Digital Human RAG API URL not configured")
            return "我是您的专属数字人助手，但当前未连接到知识库。"

        http_session = context.http_session or requests.Session()
        context.http_session = http_session
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        session_id = context.rag_session_id or self._create_rag_session(context, user_id, avatar_id, api_url, api_key)
        if not session_id:
            return "抱歉，无法建立会话。"

        now_ts = int(time.time())
        filters = {}
        if knowledge_base_id:
            filters["base_id"] = knowledge_base_id
        elif avatar_id:
            filters["base_id"] = f"kb_{avatar_id[:10]}"

        turn_payload = {
            "schema_version": "2.0",
            "meta": {
                "request_id": f"turn_{session_id}_{now_ts}",
                "user_id": user_id,
                "session_id": session_id,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(now_ts)),
                "source": "openavatarchat",
            },
            "payload": {
                "input_type": "text",
                "text_input": query,
                "client_state": {},
            },
            "extensions": {
                "realtime_fast_path": True,
            },
        }
        if filters:
            turn_payload["payload"]["options"] = {"filters": filters}

        turn_started_at = time.perf_counter()
        status, text, data = self._post_json(http_session, api_url, f"sessions/{session_id}/turns", headers, turn_payload, 30)
        logger.info(
            f"Digital Human RAG turn finished in {(time.perf_counter() - turn_started_at) * 1000:.1f} ms"
        )
        if status in {404, 410}:
            logger.warning(f"Digital Human RAG session {session_id} became stale, recreating it.")
            context.rag_session_id = None
            session_id = self._create_rag_session(context, user_id, avatar_id, api_url, api_key)
            if not session_id:
                return "抱歉，无法建立会话。"
            turn_payload["meta"]["session_id"] = session_id
            status, text, data = self._post_json(
                http_session,
                api_url,
                f"sessions/{session_id}/turns",
                headers,
                turn_payload,
                30,
            )
        if status != 200 or not data:
            logger.error(f"Digital Human RAG turn request failed: {status} {text}")
            return "抱歉，我在查询知识库时遇到了问题，请稍后再试。"
        return self._extract_response_text(data)

    def destroy_context(self, context: HandlerContext):
        rag_context = cast(DigitalHumanRAGContext, context)
        self._end_rag_session(rag_context)
        if rag_context.http_session is not None:
            rag_context.http_session.close()
            rag_context.http_session = None
        return None

    def destroy(self):
        logger.info("Destroying Digital Human RAG LLM Handler")
        super().destroy()



