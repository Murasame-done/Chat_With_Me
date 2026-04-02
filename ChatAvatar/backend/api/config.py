# backend/api/config.py
from fastapi import APIRouter, HTTPException
from typing import List

try:
    from ..models.config import ConfigCreate, ConfigResponse
    from ..services.config_service import config_service
except ImportError:
    from models.config import ConfigCreate, ConfigResponse
    from services.config_service import config_service

router = APIRouter()


@router.post("/", response_model=ConfigResponse)
async def create_config(config_data: ConfigCreate):
    """创建配置"""
    try:
        config_id = config_service.create_config(config_data)
        config = config_service.get_config(config_id)
        if not config:
            raise HTTPException(status_code=500, detail="Failed to create config")
        return config
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/", response_model=List[ConfigResponse])
async def get_configs():
    """获取所有配置"""
    try:
        configs = config_service.get_all_configs()
        return configs
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/{config_id}", response_model=ConfigResponse)
async def get_config(config_id: str):
    """获取特定配置"""
    try:
        config = config_service.get_config(config_id)
        if not config:
            raise HTTPException(status_code=404, detail="Config not found")
        return config
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.put("/{config_id}", response_model=ConfigResponse)
async def update_config(config_id: str, config_data: ConfigCreate):
    """更新配置"""
    try:
        success = config_service.update_config(config_id, config_data)
        if not success:
            raise HTTPException(status_code=404, detail="Config not found")
        
        config = config_service.get_config(config_id)
        if not config:
            raise HTTPException(status_code=500, detail="Failed to retrieve updated config")
        return config
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.delete("/{config_id}")
async def delete_config(config_id: str):
    """删除配置"""
    try:
        success = config_service.delete_config(config_id)
        if not success:
            raise HTTPException(status_code=404, detail="Config not found")
        return {"message": "Config deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

