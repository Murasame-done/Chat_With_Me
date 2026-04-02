import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict, Any
import yaml
from loguru import logger

try:
    from ..models.config import ConfigCreate, ConfigResponse
except ImportError:
    from models.config import ConfigCreate, ConfigResponse

class ConfigService:
    def __init__(self):
        self.configs_dir = Path("config")
        self.configs_dir.mkdir(exist_ok=True)

    def create_config(self, config_data: ConfigCreate) -> str:
        """创建配置"""
        config_id = str(uuid.uuid4())
        
        config_info = {
            "id": config_id,
            "name": config_data.name,
            "description": config_data.description,
            "config_data": config_data.config_data,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        config_file = self.configs_dir / f"config_{config_id}.json"
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config_info, f, ensure_ascii=False, indent=2)
        
        return config_id

    def get_config(self, config_id: str) -> Optional[ConfigResponse]:
        """获取配置"""
        config_file = self.configs_dir / f"config_{config_id}.json"
        if not config_file.exists():
            return None
        
        with open(config_file, 'r', encoding='utf-8') as f:
            config_info = json.load(f)
        
        return ConfigResponse(
            id=config_info["id"],
            name=config_info["name"],
            description=config_info["description"],
            config_data=config_info["config_data"],
            created_at=config_info["created_at"],
            updated_at=config_info.get("updated_at")
        )

    def get_all_configs(self) -> List[ConfigResponse]:
        """获取所有配置"""
        configs = []
        for json_file in self.configs_dir.glob("config_*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    config_info = json.load(f)
                    configs.append(ConfigResponse(
                        id=config_info["id"],
                        name=config_info["name"],
                        description=config_info["description"],
                        config_data=config_info["config_data"],
                        created_at=config_info["created_at"],
                        updated_at=config_info.get("updated_at")
                    ))
            except Exception as e:
                logger.error(f"Error loading config {json_file}: {e}")
        
        configs.sort(key=lambda x: x.created_at, reverse=True)
        return configs

    def update_config(self, config_id: str, config_data: ConfigCreate) -> bool:
        """更新配置"""
        config_file = self.configs_dir / f"config_{config_id}.json"
        if not config_file.exists():
            return False
        
        with open(config_file, 'r', encoding='utf-8') as f:
            existing_config = json.load(f)
        
        existing_config["name"] = config_data.name
        existing_config["description"] = config_data.description
        existing_config["config_data"] = config_data.config_data
        existing_config["updated_at"] = datetime.now().isoformat()
        
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(existing_config, f, ensure_ascii=False, indent=2)
        
        return True

    def delete_config(self, config_id: str) -> bool:
        """删除配置"""
        config_file = self.configs_dir / f"config_{config_id}.json"
        if not config_file.exists():
            return False
        
        config_file.unlink()
        return True


# 全局实例
config_service = ConfigService()
