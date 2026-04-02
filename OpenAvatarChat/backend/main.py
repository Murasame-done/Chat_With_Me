from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

try:
    from .api.avatar import router as avatar_router
    from .api.config import router as config_router
    from .api.lam import router as lam_router
    from .api.session import router as session_router
    from .api.voice import router as voice_router
except ImportError:
    from api.avatar import router as avatar_router
    from api.config import router as config_router
    from api.lam import router as lam_router
    from api.session import router as session_router
    from api.voice import router as voice_router

app = FastAPI(title="OpenAvatarChat Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(avatar_router, prefix="/api/avatars", tags=["avatars"])
app.include_router(config_router, prefix="/api/configs", tags=["configs"])
app.include_router(lam_router, prefix="/api/lam", tags=["lam"])
app.include_router(session_router, prefix="/api/sessions", tags=["sessions"])
app.include_router(voice_router, prefix="/api/voices", tags=["voices"])

project_root = Path(__file__).resolve().parents[1]

static_dir = project_root / "temp_avatar_images"
static_dir.mkdir(exist_ok=True)
app.mount("/static/temp_avatar_images", StaticFiles(directory=static_dir), name="temp_avatar_images")

voice_static_dir = project_root / "temp_voice_samples"
voice_static_dir.mkdir(exist_ok=True)
app.mount("/static/temp_voice_samples", StaticFiles(directory=voice_static_dir), name="temp_voice_samples")

lam_source_dir = project_root / "lam_assets" / "source_images"
lam_source_dir.mkdir(parents=True, exist_ok=True)
app.mount("/static/lam_source_images", StaticFiles(directory=lam_source_dir), name="lam_source_images")

frontend_path = project_root / "src/config_selector/frontend/dist"
if frontend_path.exists():
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="vue_frontend")


@app.get("/")
def read_root():
    return {"message": "OpenAvatarChat Backend API"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "OpenAvatarChat Backend"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
