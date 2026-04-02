from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

try:
    from ..services.voice_library import voice_library
except ImportError:
    from services.voice_library import voice_library

router = APIRouter()


@router.get("/")
async def list_voices(base_config: Optional[str] = None, tts_model: Optional[str] = None):
    try:
        return voice_library.list_voices(base_config=base_config, tts_model=tts_model)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@router.post("/upload")
async def upload_voice(
    voice_file: UploadFile = File(...),
    display_name: Optional[str] = Form(None),
    reference_text: Optional[str] = Form(None),
    base_config: Optional[str] = Form(None),
    tts_model: Optional[str] = Form(None),
):
    try:
        payload = voice_library.save_upload(
            file_name=voice_file.filename or "voice",
            content=await voice_file.read(),
            display_name=display_name,
            reference_text=reference_text,
            base_config=base_config,
            tts_model=tts_model,
        )
        return payload
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Internal server error") from exc
