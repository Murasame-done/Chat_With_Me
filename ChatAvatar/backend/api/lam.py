from fastapi import APIRouter, HTTPException

try:
    from ..models.avatar import LamAssetResponse
    from ..services.lam_asset_library import lam_asset_library
except ImportError:
    from models.avatar import LamAssetResponse
    from services.lam_asset_library import lam_asset_library

router = APIRouter()


@router.get("/assets", response_model=list[LamAssetResponse])
async def list_lam_assets():
    try:
        return lam_asset_library.list_assets()
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Internal server error") from exc
