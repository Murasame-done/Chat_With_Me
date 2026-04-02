import hashlib
from pathlib import Path
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Request, UploadFile
from starlette.datastructures import UploadFile as StarletteUploadFile

try:
    from ..models.avatar import (
        AvatarCreate,
        AvatarResponse,
        AvatarUpdate,
        BaseConfigResponse,
        RtcPrepareResponse,
    )
    from ..services.avatar_manager import avatar_manager
except ImportError:
    from models.avatar import AvatarCreate, AvatarResponse, AvatarUpdate, BaseConfigResponse, RtcPrepareResponse
    from services.avatar_manager import avatar_manager

router = APIRouter()
_PROJECT_ROOT = Path(__file__).resolve().parents[2]

_ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
_AVATAR_FIELDS = {
    "name",
    "persona",
    "session_type",
    "base_config",
    "tts_voice",
    "voice_reference_text",
    "rag_api_url",
    "rag_api_key",
    "llm_type",
    "initial_knowledge",
    "avatar_image_url",
    "template_base_id",
    "avatar_source_mode",
    "selected_lam_asset_id",
    "lam_asset_name",
}


def _is_upload_file(value: Any) -> bool:
    return isinstance(value, (UploadFile, StarletteUploadFile))


async def _save_avatar_image(avatar_image: UploadFile) -> str:
    filename = avatar_image.filename or "avatar"
    suffix = Path(filename).suffix.lower()
    if suffix not in _ALLOWED_IMAGE_EXTS:
        raise ValueError("Unsupported avatar image type")
    content = await avatar_image.read()
    if not content:
        raise ValueError("Avatar image is empty")
    digest = hashlib.sha256(content).hexdigest()[:16]
    target_dir = _PROJECT_ROOT / "temp_avatar_images"
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / f"{digest}{suffix}"
    target_path.write_bytes(content)
    return f"/static/temp_avatar_images/{target_path.name}"


async def _parse_avatar_payload(request: Request) -> Dict[str, Any]:
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        payload = await request.json()
        if not isinstance(payload, dict):
            raise ValueError("Invalid JSON payload")
        return {key: value for key, value in payload.items() if key in _AVATAR_FIELDS and value is not None}

    form = await request.form()
    payload: Dict[str, Any] = {}
    for key in _AVATAR_FIELDS:
        value = form.get(key)
        if _is_upload_file(value):
            continue
        if value not in (None, ""):
            payload[key] = value

    avatar_image = form.get("avatar_image")
    if _is_upload_file(avatar_image) and avatar_image.filename:
        payload["avatar_image_url"] = await _save_avatar_image(avatar_image)
    return payload


@router.post("/", response_model=AvatarResponse)
async def create_avatar(request: Request):
    try:
        payload = await _parse_avatar_payload(request)
        avatar_data = AvatarCreate(**payload)
        avatar_id = avatar_manager.create_avatar(avatar_data)
        avatar = avatar_manager.get_avatar(avatar_id)
        if not avatar:
            raise HTTPException(status_code=500, detail="Failed to create avatar")
        return avatar
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@router.get("/", response_model=list[AvatarResponse])
async def get_avatars():
    try:
        return avatar_manager.get_all_avatars()
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@router.get("/configs/base", response_model=list[BaseConfigResponse])
async def get_base_configs():
    try:
        return avatar_manager.get_base_configs()
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@router.get("/{avatar_id}", response_model=AvatarResponse)
async def get_avatar(avatar_id: str):
    try:
        avatar = avatar_manager.get_avatar(avatar_id)
        if not avatar:
            raise HTTPException(status_code=404, detail="Avatar not found")
        return avatar
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@router.put("/{avatar_id}", response_model=AvatarResponse)
async def update_avatar(avatar_id: str, request: Request):
    try:
        payload = await _parse_avatar_payload(request)
        update_data = AvatarUpdate(**payload)
        if not avatar_manager.update_avatar(avatar_id, update_data):
            raise HTTPException(status_code=404, detail="Avatar not found")
        avatar = avatar_manager.get_avatar(avatar_id)
        if not avatar:
            raise HTTPException(status_code=500, detail="Failed to load updated avatar")
        return avatar
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@router.post("/{avatar_id}/rtc/prepare", response_model=RtcPrepareResponse)
async def prepare_avatar_rtc(avatar_id: str):
    try:
        return avatar_manager.prepare_rtc(avatar_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.delete("/{avatar_id}")
async def delete_avatar(avatar_id: str):
    try:
        if not avatar_manager.delete_avatar(avatar_id):
            raise HTTPException(status_code=404, detail="Avatar not found")
        return {"message": "Avatar deleted successfully"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Internal server error") from exc
