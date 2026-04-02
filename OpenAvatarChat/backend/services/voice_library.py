from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

try:
    from ..services.avatar_manager import avatar_manager
except ImportError:
    from services.avatar_manager import avatar_manager


_ALLOWED_AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".flac"}


class VoiceLibrary:
    def __init__(self) -> None:
        self.voice_dir = Path("temp_voice_samples")
        self.meta_dir = Path("voices")
        self.voice_dir.mkdir(parents=True, exist_ok=True)
        self.meta_dir.mkdir(parents=True, exist_ok=True)
        self.builtin_voices = {
            "Bailian CosyVoice": [
                {"id": "longxiaochun", "label": "longxiaochun", "provider": "bailian", "kind": "builtin", "usable": True},
                {"id": "longxiaocheng", "label": "longxiaocheng", "provider": "bailian", "kind": "builtin", "usable": True},
            ],
            "Edge TTS": [
                {"id": "zh-CN-XiaoxiaoNeural", "label": "晓晓", "provider": "edge-tts", "kind": "builtin", "usable": True},
                {"id": "zh-CN-XiaoyiNeural", "label": "晓伊", "provider": "edge-tts", "kind": "builtin", "usable": True},
                {"id": "zh-CN-YunxiNeural", "label": "云希", "provider": "edge-tts", "kind": "builtin", "usable": True},
            ],
            "CosyVoice Local": [
                {"id": "中文女", "label": "中文女", "provider": "cosyvoice-local", "kind": "builtin", "usable": True},
                {"id": "中文男", "label": "中文男", "provider": "cosyvoice-local", "kind": "builtin", "usable": True},
            ],
        }

    def _resolve_tts_model(self, *, base_config: Optional[str], tts_model: Optional[str]) -> Optional[str]:
        if tts_model:
            return tts_model
        if base_config and base_config in avatar_manager.base_configs:
            return str(avatar_manager.base_configs[base_config]["tts_model"])
        return None

    def _metadata_path(self, voice_id: str) -> Path:
        return self.meta_dir / f"{voice_id}.json"

    def _build_public_file_url(self, file_name: str) -> Optional[str]:
        public_base_url = os.getenv("PUBLIC_BASE_URL", "").strip()
        if not public_base_url:
            return None
        return f"{public_base_url.rstrip('/')}/static/temp_voice_samples/{file_name}"

    def _list_uploaded(self, *, tts_model: Optional[str]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for meta_file in sorted(self.meta_dir.glob("voice_*.json"), reverse=True):
            payload = json.loads(meta_file.read_text(encoding="utf-8"))
            if tts_model and payload.get("tts_model") not in {None, "", tts_model}:
                continue
            rows.append(payload)
        return rows

    def list_voices(self, *, base_config: Optional[str] = None, tts_model: Optional[str] = None) -> dict[str, Any]:
        resolved_model = self._resolve_tts_model(base_config=base_config, tts_model=tts_model)
        builtin = self.builtin_voices.get(resolved_model or "", [])
        uploaded = self._list_uploaded(tts_model=resolved_model)
        return {
            "tts_model": resolved_model,
            "builtin_voices": builtin,
            "uploaded_voices": uploaded,
            "supports_upload": resolved_model in {"Bailian CosyVoice", "CosyVoice Local"},
        }

    def save_upload(
        self,
        *,
        file_name: str,
        content: bytes,
        display_name: Optional[str] = None,
        reference_text: Optional[str] = None,
        base_config: Optional[str] = None,
        tts_model: Optional[str] = None,
    ) -> dict[str, Any]:
        suffix = Path(file_name or "voice").suffix.lower()
        if suffix not in _ALLOWED_AUDIO_EXTS:
            raise ValueError("Unsupported audio type")
        if not content:
            raise ValueError("Voice file is empty")
        resolved_model = self._resolve_tts_model(base_config=base_config, tts_model=tts_model)
        digest = hashlib.sha256(content).hexdigest()[:16]
        voice_id = f"voice_{digest}"
        target_file = self.voice_dir / f"{voice_id}{suffix}"
        target_file.write_bytes(content)
        public_file_url = self._build_public_file_url(target_file.name)
        supports_clone = resolved_model == "Bailian CosyVoice"
        clone_ready = bool(public_file_url and os.getenv("DASHSCOPE_API_KEY"))
        payload = {
            "id": voice_id,
            "label": display_name or Path(file_name or voice_id).stem,
            "provider": "upload",
            "kind": "uploaded",
            "usable": False,
            "status": "clone_ready" if clone_ready else ("pending_public_url" if supports_clone else "stored"),
            "note": (
                "素材已保存，并且已经具备 DashScope 克隆初始化的前置条件。"
                if clone_ready else
                "素材已保存。要让 CosyVoice 克隆真正生效，还需要给当前服务配置公网可访问的 PUBLIC_BASE_URL。"
                if supports_clone else
                "素材已保存。当前配置暂不支持把上传音色直接用于运行时。"
            ),
            "tts_model": resolved_model,
            "file_url": f"/static/temp_voice_samples/{target_file.name}",
            "file_path": str(target_file.resolve()),
            "public_file_url": public_file_url,
            "reference_text": reference_text,
            "runtime_voice_id": None,
            "clone_target_model": os.getenv("DASHSCOPE_CLONE_TARGET_MODEL", "cosyvoice-v3.5-plus"),
            "created_at": datetime.now().isoformat(),
        }
        self._metadata_path(voice_id).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return payload


voice_library = VoiceLibrary()
