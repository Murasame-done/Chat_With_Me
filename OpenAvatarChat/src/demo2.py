# src/demo2.py (修复版)
import sys
import os
from pathlib import Path

# 重要：在任何其他导入之前，立即添加src目录到路径
src_dir = Path(__file__).resolve().parent  # src目录
project_root = Path(__file__).resolve().parent.parent  # 项目根目录

# 将src目录添加到路径最前面
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

# 移除可能导致冲突的当前目录
try:
    sys.path.remove('')
except ValueError:
    pass

# 打印调试信息
print(f"[DEBUG] src_dir: {src_dir}")
print(f"[DEBUG] project_root: {project_root}")
print(f"[DEBUG] sys.path: {sys.path[:3]}")

# 现在可以安全地导入模块了
import argparse
import asyncio
import uvicorn
from fastapi import FastAPI
from loguru import logger
from chat_engine.core.chat_engine import ChatEngine
from chat_engine.data_models.chat_engine_config_data import ChatEngineConfigData
from engine_utils.service_config_loader import ServiceConfigLoader
from config_selector.config_service import config_service


async def start_chat_engine_with_config(config_path: str):
    """使用指定配置文件启动聊天引擎"""
    try:
        logger.info(f"Loading config from: {config_path}")
        config_data = ServiceConfigLoader.load_from_file(config_path)
        chat_engine_config = ChatEngineConfigData(**config_data)
        
        chat_engine = ChatEngine(chat_engine_config)
        await chat_engine.initialize()
        
        logger.info("Chat engine initialized successfully")
        return chat_engine
    except Exception as e:
        logger.error(f"Error starting chat engine: {e}")
        raise


def create_app(config_path: str = None):
    """创建 FastAPI 应用"""
    app = FastAPI(title="OpenAvatarChat Config Selector")
    
    # 设置配置选择服务路由
    config_service.setup_routes(app)
    
    # 如果提供了初始配置，则启动引擎
    if config_path:
        @app.on_event("startup")
        async def startup_event():
            try:
                config_service.chat_engine = await start_chat_engine_with_config(config_path)
                config_service.selected_config = config_path.split('/')[-1] if '/' in config_path else config_path.split('\\')[-1]
                logger.info(f"Started with initial config: {config_service.selected_config}")
            except Exception as e:
                logger.error(f"Failed to start with initial config: {e}")
    
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OpenAvatarChat with Config Selection")
    parser.add_argument("--config_path", type=str, default=None, help="Initial config file path")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host address")
    parser.add_argument("--port", type=int, default=8000, help="Port number")
    
    args = parser.parse_args()
    
    app = create_app(args.config_path)
    
    logger.info(f"Starting server on {args.host}:{args.port}")
    uvicorn.run(app, host=args.host, port=args.port)