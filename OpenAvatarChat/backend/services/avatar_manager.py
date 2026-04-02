import json
import os
import subprocess
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
import yaml
from loguru import logger

try:
    from ..models.avatar import AvatarCreate, AvatarResponse, BaseConfigResponse, RtcPrepareResponse
    from .lam_asset_library import lam_asset_library
except ImportError:
    from models.avatar import AvatarCreate, AvatarResponse, BaseConfigResponse, RtcPrepareResponse
    from services.lam_asset_library import lam_asset_library


class AvatarManager:
    def __init__(self):
        self.project_root = Path(__file__).resolve().parents[2]
        self.workspace_root = Path(__file__).resolve().parents[3]
        self.avatars_dir = self.project_root / "avatars"
        self.configs_dir = self.project_root / "config"
        self.voice_dir = self.project_root / "voices"
        self.temp_avatar_dir = self.project_root / "temp_avatar_images"
        self.temp_voice_dir = self.project_root / "temp_voice_samples"
        self.avatars_dir.mkdir(parents=True, exist_ok=True)
        self.configs_dir.mkdir(parents=True, exist_ok=True)
        self.base_configs = {
            "liteavatar_bailian": {
                "render_model": "LiteAvatar",
                "tts_model": "Bailian CosyVoice",
                "default_voice": "longxiaochun",
                "description": "LiteAvatar + Bailian TTS 配置",
            },
            "musetalk_edgetts": {
                "render_model": "MuseTalk",
                "tts_model": "Edge TTS",
                "default_voice": "zh-CN-XiaoxiaoNeural",
                "description": "MuseTalk + Edge TTS 配置",
            },
            "musetalk_bailian": {
                "render_model": "MuseTalk",
                "tts_model": "Bailian CosyVoice",
                "default_voice": "longxiaochun",
                "description": "MuseTalk + Bailian TTS 配置（支持自定义图片）",
            },
            "lam_edgetts": {
                "render_model": "LAM",
                "tts_model": "Edge TTS",
                "default_voice": "zh-CN-XiaoxiaoNeural",
                "description": "LAM + Edge TTS 配置（支持自定义图片）",
            },
            "lam_bailian": {
                "render_model": "LAM",
                "tts_model": "Bailian CosyVoice",
                "default_voice": "longxiaochun",
                "description": "LAM + Bailian TTS 配置（支持自定义图片）",
            },
            "qwen_omni_bailian": {
                "render_model": "LiteAvatar",
                "tts_model": "Bailian CosyVoice",
                "default_voice": "longxiaochun",
                "description": "Qwen Omni + Bailian TTS 配置",
            },
        }

    def _now(self) -> str:
        return datetime.now().isoformat()

    def _model_dump(self, model) -> Dict[str, Any]:
        if hasattr(model, "model_dump"):
            return model.model_dump(exclude_none=True)
        return model.dict(exclude_none=True)

    def _resolve_base_config_info(self, base_config: Optional[str], session_type: Optional[str]) -> Dict[str, Any]:
        default_base = "qwen_omni_bailian" if session_type == "temporary" else "liteavatar_bailian"
        return self.base_configs.get(base_config or "", self.base_configs[default_base])

    def _resolve_rag_api_url(self, avatar_info: Dict[str, Any]) -> str:
        return avatar_info.get("rag_api_url") or os.getenv("DIGITAL_HUMAN_RAG_API_URL", "http://127.0.0.1:9000")

    def _avatar_info_path(self, avatar_id: str) -> Path:
        return self.avatars_dir / f"{avatar_id}.json"

    def _load_avatar_info(self, avatar_id: str) -> Optional[Dict[str, Any]]:
        info_file = self._avatar_info_path(avatar_id)
        if not info_file.exists():
            return None
        with info_file.open("r", encoding="utf-8") as file:
            avatar_info = json.load(file)
        if self._normalize_avatar_info(avatar_id, avatar_info):
            self._save_avatar_info(avatar_id, avatar_info)
        return avatar_info

    def _save_avatar_info(self, avatar_id: str, avatar_info: Dict[str, Any]) -> None:
        with self._avatar_info_path(avatar_id).open("w", encoding="utf-8") as file:
            json.dump(avatar_info, file, ensure_ascii=False, indent=2)

    def _normalize_avatar_info(self, avatar_id: str, avatar_info: Dict[str, Any]) -> bool:
        changed = False
        avatar_info.setdefault("id", avatar_id)
        base_config_info = self._resolve_base_config_info(avatar_info.get("base_config"), avatar_info.get("session_type"))
        render_model = base_config_info["render_model"]

        if render_model == "LAM":
            source_mode = avatar_info.get("avatar_source_mode")
            if source_mode not in {"existing", "custom"}:
                avatar_info["avatar_source_mode"] = "custom" if avatar_info.get("avatar_image_url") else "existing"
                changed = True
            if avatar_info.get("avatar_source_mode") == "existing" and not avatar_info.get("selected_lam_asset_id"):
                default_asset_id = lam_asset_library.get_default_asset_id()
                if default_asset_id:
                    avatar_info["selected_lam_asset_id"] = default_asset_id
                    changed = True
            if avatar_info.get("avatar_source_mode") == "custom" and not avatar_info.get("selected_lam_asset_id"):
                local_image = self._resolve_local_image_source(avatar_info.get("avatar_image_url"))
                if local_image:
                    asset = lam_asset_library.upsert_generated_asset(
                        asset_id=f"lam_{avatar_id}",
                        source_image_path=local_image,
                        display_name=avatar_info.get("name") or f"lam_{avatar_id}",
                    )
                    avatar_info["selected_lam_asset_id"] = asset.id
                    avatar_info["avatar_image_url"] = asset.preview_image_url
                    changed = True
        else:
            if not avatar_info.get("avatar_source_mode"):
                avatar_info["avatar_source_mode"] = "existing"
                changed = True
            if avatar_info.get("selected_lam_asset_id"):
                avatar_info["selected_lam_asset_id"] = None
                changed = True
        return changed

    def _resolve_local_image_source(self, avatar_image_url: Optional[str]) -> Optional[str]:
        if not avatar_image_url:
            return None
        if avatar_image_url.startswith("/static/temp_avatar_images/"):
            file_name = Path(avatar_image_url).name
            local_path = self.temp_avatar_dir / file_name
            if local_path.exists():
                return str(local_path.resolve())
        if avatar_image_url.startswith("/static/lam_source_images/"):
            file_name = Path(avatar_image_url).name
            local_path = lam_asset_library.source_images_dir / file_name
            if local_path.exists():
                return str(local_path.resolve())
        candidate = Path(avatar_image_url)
        if candidate.exists():
            return str(candidate.resolve())
        return None

    def _resolve_local_voice_source(self, voice_meta: Optional[Dict[str, Any]]) -> Optional[str]:
        if not voice_meta:
            return None
        file_path = voice_meta.get("file_path")
        if file_path and Path(file_path).exists():
            return str(Path(file_path).resolve())
        file_url = voice_meta.get("file_url")
        if isinstance(file_url, str) and file_url.startswith("/static/temp_voice_samples/"):
            file_name = Path(file_url).name
            local_path = self.temp_voice_dir / file_name
            if local_path.exists():
                return str(local_path.resolve())
        return None

    def _load_voice_metadata(self, voice_id: str) -> Optional[Dict[str, Any]]:
        if not voice_id or not voice_id.startswith("voice_"):
            return None
        meta_path = self.voice_dir / f"{voice_id}.json"
        if not meta_path.exists():
            return None
        with meta_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _candidate_rag_urls(self, base_url: str, route_path: str) -> List[str]:
        clean_base = base_url.rstrip("/")
        route = route_path.lstrip("/")
        explicit_prefix = os.getenv("DIGITAL_HUMAN_RAG_API_PREFIX")
        prefixes: List[str] = []
        if explicit_prefix:
            prefixes.append(explicit_prefix)
        elif clean_base.endswith("/api/v1") or clean_base.endswith("/api"):
            prefixes.append("")
        else:
            prefixes.extend(["/api/v1", "/api"])
        urls = []
        for prefix in prefixes:
            if prefix:
                urls.append(f"{clean_base}{prefix}/{route}")
            else:
                urls.append(f"{clean_base}/{route}")
        return urls

    def _request_rag(self, method: str, base_url: str, route_path: str, **kwargs) -> Optional[requests.Response]:
        last_response = None
        for url in self._candidate_rag_urls(base_url, route_path):
            try:
                response = requests.request(method, url, **kwargs)
                last_response = response
                if response.status_code < 500 and response.status_code != 404:
                    return response
            except requests.RequestException as exc:
                logger.warning(f"RAG request failed for {url}: {exc}")
        return last_response

    def _build_turn_config(self) -> Optional[Dict[str, Any]]:
        urls_raw = os.getenv("OPENAVATAR_TURN_URLS") or os.getenv("RTC_TURN_URLS")
        username = os.getenv("OPENAVATAR_TURN_USERNAME") or os.getenv("RTC_TURN_USERNAME")
        credential = os.getenv("OPENAVATAR_TURN_CREDENTIAL") or os.getenv("RTC_TURN_CREDENTIAL")
        if not urls_raw or not username or not credential:
            return None
        urls = [item.strip() for item in urls_raw.split(",") if item.strip()]
        if not urls:
            return None
        return {
            "turn_provider": "turn_server",
            "urls": urls,
            "username": username,
            "credential": credential,
        }

    def _get_tts_handler(
        self,
        tts_model: str,
        voice: str,
        voice_reference_text: Optional[str],
        fallback_voice: str,
    ) -> Dict[str, Any]:
        if tts_model == "Edge TTS":
            return {
                "Edge_TTS": {
                    "enabled": True,
                    "module": "tts/edgetts/tts_handler_edgetts",
                    "voice": voice,
                }
            }
        voice_meta = self._load_voice_metadata(voice)
        if voice_meta:
            clone_target_model = voice_meta.get("clone_target_model") or os.getenv(
                "DASHSCOPE_CLONE_TARGET_MODEL",
                "cosyvoice-v3.5-plus",
            )
            runtime_voice_id = voice_meta.get("runtime_voice_id")
            payload = {
                "enabled": True,
                "module": "tts/bailian_tts/tts_handler_cosyvoice_bailian",
                "voice": runtime_voice_id or fallback_voice,
                "fallback_voice": fallback_voice,
                "model_name": clone_target_model if runtime_voice_id else "cosyvoice-v1",
                "clone_target_model": clone_target_model,
            }
            local_voice_path = self._resolve_local_voice_source(voice_meta)
            if local_voice_path:
                payload["ref_audio_path"] = local_voice_path
            if voice_reference_text or voice_meta.get("reference_text"):
                payload["ref_audio_text"] = voice_reference_text or voice_meta.get("reference_text")
            if voice_meta.get("public_file_url"):
                payload["ref_audio_public_url"] = voice_meta.get("public_file_url")
            return {"CosyVoice": payload}
        return {
            "CosyVoice": {
                "enabled": True,
                "module": "tts/bailian_tts/tts_handler_cosyvoice_bailian",
                "voice": voice,
                "fallback_voice": fallback_voice,
                "model_name": "cosyvoice-v1",
            }
        }

    def _resolve_lam_asset(self, avatar_info: Dict[str, Any]):
        asset = lam_asset_library.get_asset(avatar_info.get("selected_lam_asset_id"))
        if asset:
            return asset
        default_asset_id = lam_asset_library.get_default_asset_id()
        return lam_asset_library.get_asset(default_asset_id) if default_asset_id else None

    def _get_avatar_handler(self, render_model: str, avatar_info: Dict[str, Any]) -> Dict[str, Any]:
        image_source = self._resolve_local_image_source(avatar_info.get("avatar_image_url"))
        if render_model == "MuseTalk":
            payload = {
                "module": "avatar/musetalk/avatar_handler_musetalk",
                "fps": 20,
            }
            if image_source:
                payload["avatar_video_path"] = image_source
            return {"AvatarMusetalk": payload}
        if render_model == "LAM":
            asset = self._resolve_lam_asset(avatar_info)
            asset_path = asset.asset_path if asset and asset.asset_path else ""
            return {
                "LamClient": {
                    "module": "client/h5_rendering_client/client_handler_lam",
                    "asset_path": asset_path,
                    "connection_ttl": 900,
                },
                "LAM_Driver": {
                    "module": "avatar/lam/avatar_handler_lam_audio2expression",
                },
            }
        return {
            "LiteAvatar": {
                "module": "avatar/liteavatar/avatar_handler_liteavatar",
                "avatar_name": "20250408/sample_data",
                "fps": 25,
            }
        }

    def _get_llm_handler(
        self,
        llm_type: str,
        avatar_id: str,
        avatar_info: Dict[str, Any],
        knowledge_base_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if llm_type == "Digital Human RAG":
            return {
                "DigitalHumanRAG": {
                    "enabled": True,
                    "module": "llm/digital_human_rag/llm_handler_digital_human_rag",
                    "digital_human_rag_api_url": self._resolve_rag_api_url(avatar_info),
                    "digital_human_rag_api_key": avatar_info.get("rag_api_key"),
                    "default_avatar_id": avatar_id,
                    "default_user_id": f"user_{avatar_id[:8]}",
                    "knowledge_base_id": knowledge_base_id,
                    "enable_media_input": True,
                    "system_prompt": avatar_info.get("persona"),
                }
            }
        if llm_type == "RAG Avatar":
            return {
                "RagAvatarLLM": {
                    "enabled": True,
                    "module": "llm/rag_avatar/llm_handler_rag_avatar",
                    "rag_api_url": avatar_info.get("rag_api_url"),
                    "rag_api_key": avatar_info.get("rag_api_key"),
                    "default_avatar_id": avatar_id,
                    "enable_media_input": True,
                    "system_prompt": avatar_info.get("persona"),
                }
            }
        return {
            "OpenAICompatibleLLM": {
                "enabled": True,
                "module": "llm/openai_compatible/llm_handler_openai_compatible",
                "api_base": os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1"),
                "api_key": os.getenv("OPENAI_API_KEY", ""),
                "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                "system_prompt": avatar_info.get("persona"),
            }
        }

    def _generate_avatar_config(
        self,
        avatar_id: str,
        avatar_info: Dict[str, Any],
        knowledge_base_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        base_config = self._resolve_base_config_info(avatar_info.get("base_config"), avatar_info.get("session_type"))
        avatar_handler = self._get_avatar_handler(base_config["render_model"], avatar_info)
        tts_handler = self._get_tts_handler(
            base_config["tts_model"],
            avatar_info.get("tts_voice") or base_config["default_voice"],
            avatar_info.get("voice_reference_text"),
            base_config["default_voice"],
        )
        llm_handler = self._get_llm_handler(
            avatar_info.get("llm_type") or "RAG Avatar",
            avatar_id,
            avatar_info,
            knowledge_base_id,
        )
        rtc_client_config = {
            "module": "client/rtc_client/client_handler_rtc",
            "connection_ttl": 900,
        }
        turn_config = self._build_turn_config()
        if turn_config:
            rtc_client_config["turn_config"] = turn_config
        return {
            "default": {
                "logger": {"log_level": "INFO"},
                "service": {
                    "host": "0.0.0.0",
                    "port": 8282,
                    "cert_file": "ssl_certs/localhost.crt",
                    "cert_key": "ssl_certs/localhost.key",
                },
                "chat_engine": {
                    "model_root": "models",
                    "concurrent_limit": 2,
                    "handler_search_path": ["src/handlers"],
                    "handler_configs": {
                        "RtcClient": rtc_client_config,
                        "SileroVad": {
                            "module": "vad/silerovad/vad_handler_silero",
                            "speaking_threshold": 0.5,
                            "start_delay": 2048,
                            "end_delay": 5000,
                            "buffer_look_back": 5000,
                            "speech_padding": 512,
                        },
                        "SenseVoice": {
                            "enabled": True,
                            "module": "asr/sensevoice/asr_handler_sensevoice",
                            "model_name": "iic/SenseVoiceSmall",
                        },
                        **tts_handler,
                        **llm_handler,
                        **avatar_handler,
                    },
                },
            }
        }

    def _apply_lam_settings(
        self,
        avatar_id: str,
        avatar_info: Dict[str, Any],
        previous_info: Optional[Dict[str, Any]] = None,
    ) -> None:
        previous = previous_info or {}
        base_config_info = self._resolve_base_config_info(avatar_info.get("base_config"), avatar_info.get("session_type"))
        if base_config_info["render_model"] != "LAM":
            avatar_info["avatar_source_mode"] = avatar_info.get("avatar_source_mode") or previous.get("avatar_source_mode") or "existing"
            avatar_info["selected_lam_asset_id"] = None
            return

        requested_mode = avatar_info.get("avatar_source_mode") or previous.get("avatar_source_mode")
        if requested_mode not in {"existing", "custom"}:
            requested_mode = "custom" if avatar_info.get("avatar_image_url") else "existing"

        if requested_mode == "custom":
            source_image_url = avatar_info.get("avatar_image_url") or previous.get("avatar_image_url")
            local_image = self._resolve_local_image_source(source_image_url)
            if not local_image:
                raise ValueError("选择自定义形象时需要上传头像图片")
            asset_id = previous.get("selected_lam_asset_id") if previous.get("avatar_source_mode") == "custom" else None
            asset_id = asset_id or f"lam_{avatar_id}"
            should_regenerate = (
                source_image_url != previous.get("avatar_image_url")
                or asset_id != previous.get("selected_lam_asset_id")
                or not lam_asset_library.get_asset(asset_id)
            )
            asset = (
                lam_asset_library.upsert_generated_asset(
                    asset_id=asset_id,
                    source_image_path=local_image,
                    display_name=avatar_info.get("lam_asset_name") or avatar_info.get("name") or asset_id,
                )
                if should_regenerate
                else lam_asset_library.get_asset(asset_id)
            )
            avatar_info["avatar_source_mode"] = "custom"
            avatar_info["selected_lam_asset_id"] = asset_id
            if asset and asset.preview_image_url:
                avatar_info["avatar_image_url"] = asset.preview_image_url
            return

        selected_asset_id = (
            avatar_info.get("selected_lam_asset_id")
            or previous.get("selected_lam_asset_id")
            or lam_asset_library.get_default_asset_id()
        )
        asset = lam_asset_library.get_asset(selected_asset_id) if selected_asset_id else None
        if not asset:
            raise ValueError("当前没有可用的 LAM 现有形象")
        avatar_info["avatar_source_mode"] = "existing"
        avatar_info["selected_lam_asset_id"] = asset.id
        avatar_info["avatar_image_url"] = asset.preview_image_url

    def create_avatar(self, avatar_data: AvatarCreate) -> str:
        avatar_id = str(uuid.uuid4())
        avatar_info = self._model_dump(avatar_data)
        avatar_info["id"] = avatar_id
        self._apply_lam_settings(avatar_id, avatar_info)

        knowledge_base_id = None
        if avatar_info.get("session_type") == "persistent":
            knowledge_base_id = self._register_avatar_to_rag(avatar_id, avatar_info)

        config = self._generate_avatar_config(avatar_id, avatar_info, knowledge_base_id)
        config_filename = self.configs_dir / f"avatar_{avatar_id}.yaml"
        with config_filename.open("w", encoding="utf-8") as file:
            yaml.safe_dump(config, file, allow_unicode=True, sort_keys=False)

        now = self._now()
        avatar_info.update(
            {
                "knowledge_base_id": knowledge_base_id,
                "created_at": now,
                "updated_at": now,
                "config_file": str(config_filename.resolve()),
            }
        )
        self._save_avatar_info(avatar_id, avatar_info)
        return avatar_id

    def _register_avatar_to_rag(self, avatar_id: str, avatar_info: Dict[str, Any]) -> Optional[str]:
        rag_api_url = self._resolve_rag_api_url(avatar_info)
        headers = {"Content-Type": "application/json"}
        if avatar_info.get("rag_api_key"):
            headers["Authorization"] = f"Bearer {avatar_info['rag_api_key']}"

        payload = {
            "meta": {
                "request_id": f"kb_create_{avatar_id}",
                "timestamp": self._now(),
                "source": "openavatarchat",
            },
            "payload": {
                "name": f"{avatar_info.get('name')}_knowledge_base",
                "description": f"Knowledge base for avatar {avatar_info.get('name')} ({avatar_id})",
                "namespace": avatar_id,
                "route": "auto",
                "knowledge_type": "avatar_knowledge",
                "tags": ["avatar", "knowledge", "personalized"],
            },
            "extensions": {},
        }
        response = self._request_rag("post", rag_api_url, "knowledge/bases", headers=headers, json=payload, timeout=30)
        if response is None:
            logger.error(f"Failed to reach Digital Human RAG for avatar {avatar_id}")
            return None
        if response.status_code != 200:
            logger.error(f"Failed to create knowledge base for avatar {avatar_id}: {response.text}")
            return None

        response_json = response.json()
        base_id = response_json.get("payload", {}).get("base_id")
        if not base_id:
            logger.warning(f"Knowledge base response missing base_id for avatar {avatar_id}")
            return None

        self._import_initial_knowledge(avatar_id, base_id, avatar_info, headers)
        return base_id

    def _import_initial_knowledge(
        self,
        avatar_id: str,
        base_id: Optional[str],
        avatar_info: Dict[str, Any],
        headers: Dict[str, str],
    ) -> None:
        if not base_id:
            return
        rag_api_url = self._resolve_rag_api_url(avatar_info)
        documents = []
        if avatar_info.get("persona"):
            documents.append(
                {
                    "title": "Avatar Persona",
                    "content": avatar_info["persona"],
                    "source_path": f"avatar_{avatar_id}/persona.md",
                    "metadata": {"avatar_id": avatar_id, "doc_type": "persona"},
                }
            )
        if avatar_info.get("initial_knowledge"):
            documents.append(
                {
                    "title": "Initial Knowledge",
                    "content": avatar_info["initial_knowledge"],
                    "source_path": f"avatar_{avatar_id}/initial_knowledge.md",
                    "metadata": {"avatar_id": avatar_id, "doc_type": "initial_knowledge"},
                }
            )
        if not documents:
            return

        payload = {
            "meta": {
                "request_id": f"kb_ingest_{avatar_id}",
                "timestamp": self._now(),
                "source": "openavatarchat",
            },
            "payload": {"documents": documents},
            "extensions": {},
        }
        response = self._request_rag(
            "post",
            rag_api_url,
            f"knowledge/bases/{base_id}/documents",
            headers=headers,
            json=payload,
            timeout=30,
        )
        if response is None or response.status_code != 200:
            logger.warning(f"Failed to import initial knowledge for avatar {avatar_id}")

    def _build_avatar_response(self, avatar_info: Dict[str, Any]) -> AvatarResponse:
        base_config_info = self._resolve_base_config_info(avatar_info.get("base_config"), avatar_info.get("session_type"))
        render_model = base_config_info["render_model"]
        asset = self._resolve_lam_asset(avatar_info) if render_model == "LAM" else None
        avatar_image_url = avatar_info.get("avatar_image_url")
        realtime_status = "ready"
        realtime_available = True
        selected_lam_asset_name = None
        selected_lam_asset_status = None
        selected_lam_asset_source_type = None
        selected_lam_asset_preview_url = None
        selected_lam_asset_error = None

        if render_model == "LAM":
            realtime_available = False
            realtime_status = "error"
            if asset:
                selected_lam_asset_name = asset.name
                selected_lam_asset_status = asset.status
                selected_lam_asset_source_type = asset.source_type
                selected_lam_asset_preview_url = asset.preview_image_url
                selected_lam_asset_error = asset.error_message
                if not avatar_image_url and asset.preview_image_url:
                    avatar_image_url = asset.preview_image_url
                if lam_asset_library.is_ready(asset.status):
                    realtime_available = True
                    realtime_status = "ready"
                elif lam_asset_library.is_initializing(asset.status):
                    realtime_status = "initializing"
            elif avatar_info.get("avatar_source_mode") == "custom":
                realtime_status = "initializing"

        return AvatarResponse(
            id=avatar_info["id"],
            name=avatar_info["name"],
            persona=avatar_info["persona"],
            session_type=avatar_info["session_type"],
            base_config=avatar_info["base_config"],
            tts_voice=avatar_info["tts_voice"],
            voice_reference_text=avatar_info.get("voice_reference_text"),
            created_at=avatar_info["created_at"],
            updated_at=avatar_info.get("updated_at"),
            config_file=avatar_info.get("config_file"),
            rag_api_url=avatar_info.get("rag_api_url"),
            llm_type=avatar_info.get("llm_type"),
            knowledge_base_id=avatar_info.get("knowledge_base_id"),
            template_base_id=avatar_info.get("template_base_id"),
            avatar_image_url=avatar_image_url,
            render_model=render_model,
            tts_model=base_config_info["tts_model"],
            avatar_source_mode=avatar_info.get("avatar_source_mode"),
            selected_lam_asset_id=avatar_info.get("selected_lam_asset_id"),
            selected_lam_asset_name=selected_lam_asset_name,
            selected_lam_asset_status=selected_lam_asset_status,
            selected_lam_asset_source_type=selected_lam_asset_source_type,
            selected_lam_asset_preview_url=selected_lam_asset_preview_url,
            selected_lam_asset_error=selected_lam_asset_error,
            realtime_status=realtime_status,
            realtime_available=realtime_available,
        )

    def get_avatar(self, avatar_id: str) -> Optional[AvatarResponse]:
        avatar_info = self._load_avatar_info(avatar_id)
        if not avatar_info:
            return None
        return self._build_avatar_response(avatar_info)

    def get_all_avatars(self) -> List[AvatarResponse]:
        avatars: List[AvatarResponse] = []
        for json_file in self.avatars_dir.glob("*.json"):
            try:
                with json_file.open("r", encoding="utf-8") as file:
                    avatar_info = json.load(file)
                avatar_id = avatar_info.get("id") or json_file.stem
                if self._normalize_avatar_info(avatar_id, avatar_info):
                    self._save_avatar_info(avatar_id, avatar_info)
                avatars.append(self._build_avatar_response(avatar_info))
            except Exception as exc:
                logger.error(f"Error loading avatar info {json_file}: {exc}")
        avatars.sort(key=lambda item: item.created_at, reverse=True)
        return avatars

    def update_avatar(self, avatar_id: str, update_data) -> bool:
        avatar_info = self._load_avatar_info(avatar_id)
        if not avatar_info:
            return False

        previous_info = dict(avatar_info)
        updates = self._model_dump(update_data)
        avatar_info.update(updates)
        avatar_info["updated_at"] = self._now()
        self._apply_lam_settings(avatar_id, avatar_info, previous_info)

        if avatar_info.get("session_type") == "persistent" and not avatar_info.get("knowledge_base_id"):
            avatar_info["knowledge_base_id"] = self._register_avatar_to_rag(avatar_id, avatar_info)
        elif avatar_info.get("session_type") == "persistent" and updates.get("initial_knowledge"):
            headers = {"Content-Type": "application/json"}
            if avatar_info.get("rag_api_key"):
                headers["Authorization"] = f"Bearer {avatar_info['rag_api_key']}"
            self._import_initial_knowledge(avatar_id, avatar_info.get("knowledge_base_id"), avatar_info, headers)

        config = self._generate_avatar_config(avatar_id, avatar_info, avatar_info.get("knowledge_base_id"))
        config_filename = Path(avatar_info.get("config_file") or (self.configs_dir / f"avatar_{avatar_id}.yaml"))
        with config_filename.open("w", encoding="utf-8") as file:
            yaml.safe_dump(config, file, allow_unicode=True, sort_keys=False)
        avatar_info["config_file"] = str(config_filename.resolve())
        self._save_avatar_info(avatar_id, avatar_info)
        return True

    def delete_avatar(self, avatar_id: str) -> bool:
        avatar_info = self._load_avatar_info(avatar_id)
        if not avatar_info:
            return False

        config_file = Path(avatar_info.get("config_file") or (self.configs_dir / f"avatar_{avatar_id}.yaml"))
        if config_file.exists():
            config_file.unlink()
        self._avatar_info_path(avatar_id).unlink(missing_ok=True)

        if avatar_info.get("session_type") == "persistent" and avatar_info.get("knowledge_base_id"):
            logger.warning(
                f"Digital Human RAG delete API is unavailable. Knowledge base {avatar_info['knowledge_base_id']} for avatar {avatar_id} remains on the RAG side."
            )
        return True

    def get_base_configs(self) -> List[BaseConfigResponse]:
        return [
            BaseConfigResponse(
                id=key,
                name=value["description"],
                render_model=value["render_model"],
                tts_model=value["tts_model"],
                default_voice=value["default_voice"],
                description=value["description"],
            )
            for key, value in self.base_configs.items()
        ]

    def _resolve_rtc_prepare_command(self, config_file: Optional[str]) -> Optional[str]:
        if not config_file:
            return None
        config_path = Path(config_file)
        command_template = os.getenv("OPENAVATAR_RTC_SWITCH_COMMAND_TEMPLATE")
        if command_template:
            return command_template.format(
                config_file=str(config_path.resolve()),
                project_root=str(self.project_root.resolve()),
                workspace_root=str(self.workspace_root.resolve()),
            )
        script_path_raw = os.getenv("OPENAVATAR_RTC_START_SCRIPT")
        if script_path_raw:
            script_path = Path(script_path_raw)
            if script_path.exists() and os.name != "nt":
                return f'bash "{script_path.resolve()}" "{config_path.resolve()}"'
        fallback_candidates = [
            self.workspace_root / "start_openavatar_rtc_8282.sh",
            self.workspace_root / "._server_sync" / "start_openavatar_rtc_8282.sh",
        ]
        if os.name != "nt":
            for fallback_script in fallback_candidates:
                if fallback_script.exists():
                    return f'bash "{fallback_script.resolve()}" "{config_path.resolve()}"'
        return None

    def prepare_rtc(self, avatar_id: str) -> RtcPrepareResponse:
        avatar = self.get_avatar(avatar_id)
        if not avatar:
            raise ValueError("Avatar not found")

        if not avatar.realtime_available:
            if avatar.realtime_status == "initializing":
                message = "LAM 形象仍在初始化，数字人卡片暂不可用"
            else:
                message = "当前数字人的实时形象不可用，请先检查 LAM 资产状态"
            return RtcPrepareResponse(
                avatar_id=avatar.id,
                status=avatar.realtime_status or "error",
                message=message,
                realtime_available=False,
                render_model=avatar.render_model,
                config_file=avatar.config_file,
                selected_lam_asset_id=avatar.selected_lam_asset_id,
                selected_lam_asset_status=avatar.selected_lam_asset_status,
            )

        command = self._resolve_rtc_prepare_command(avatar.config_file)
        if command:
            logger.info(f"Preparing RTC for avatar {avatar_id}: {command}")
            result = subprocess.run(
                command,
                shell=True,
                cwd=str(self.workspace_root.resolve()),
                capture_output=True,
                text=True,
                timeout=int(os.getenv("OPENAVATAR_RTC_PREPARE_TIMEOUT_SECONDS", "180")),
            )
            if result.returncode != 0:
                error_text = (result.stderr or result.stdout or "RTC prepare failed").strip()
                raise RuntimeError(error_text[-1000:])
            message = "实时会话实例已切换到当前数字人配置"
        else:
            message = "当前数字人已就绪；未配置自动切换脚本时，请确认 8282 正在使用该配置"

        return RtcPrepareResponse(
            avatar_id=avatar.id,
            status="ready",
            message=message,
            realtime_available=True,
            render_model=avatar.render_model,
            config_file=avatar.config_file,
            selected_lam_asset_id=avatar.selected_lam_asset_id,
            selected_lam_asset_status=avatar.selected_lam_asset_status,
        )


avatar_manager = AvatarManager()
