# src/config_selector/config_service.py
import asyncio
import json
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException
from loguru import logger
from .config_scanner import config_scanner
from ..demo import start_chat_engine_with_config  # 假设这是启动引擎的函数


class ConfigService:
    def __init__(self):
        self.active_engines = {}  # 存储活跃的引擎实例
        self.selected_config = None
        self.chat_engine = None
    
    def setup_routes(self, app: FastAPI):
        """设置配置选择相关的路由"""
        
        @app.get("/api/configs")
        async def get_available_configs():
            """获取所有可用的配置文件"""
            configs = config_scanner.scan_configs()
            return {"configs": configs}
        
        @app.post("/api/configs/select")
        async def select_config(config_name: str):
            """选择并启动指定的配置"""
            configs = config_scanner.scan_configs()
            config_paths = {cfg['name']: cfg['path'] for cfg in configs}
            
            if config_name not in config_paths:
                raise HTTPException(status_code=404, detail=f"Config {config_name} not found")
            
            config_path = config_paths[config_name]
            
            try:
                # 停止当前引擎（如果有）
                if self.chat_engine:
                    await self.stop_current_engine()
                
                # 启动新引擎
                self.chat_engine = await start_chat_engine_with_config(config_path)
                self.selected_config = config_name
                
                return {
                    "status": "success", 
                    "message": f"Config {config_name} selected and engine started",
                    "config": config_name
                }
            except Exception as e:
                logger.error(f"Error starting engine with config {config_name}: {e}")
                raise HTTPException(status_code=500, detail=f"Failed to start engine: {str(e)}")
        
        @app.post("/api/engine/stop")
        async def stop_engine():
            """停止当前运行的引擎"""
            if self.chat_engine:
                await self.stop_current_engine()
                return {"status": "success", "message": "Engine stopped"}
            return {"status": "info", "message": "No active engine to stop"}
        
        @app.get("/api/engine/status")
        async def get_engine_status():
            """获取当前引擎状态"""
            return {
                "active": self.chat_engine is not None,
                "selected_config": self.selected_config,
                "configs": config_scanner.scan_configs()
            }
    
    async def stop_current_engine(self):
        """停止当前引擎"""
        if self.chat_engine:
            # 这里需要根据实际的引擎停止方法进行调整
            try:
                if hasattr(self.chat_engine, 'shutdown'):
                    await self.chat_engine.shutdown()
                elif hasattr(self.chat_engine, 'stop'):
                    self.chat_engine.stop()
                self.chat_engine = None
                self.selected_config = None
            except Exception as e:
                logger.error(f"Error stopping engine: {e}")
            finally:
                self.chat_engine = None
                self.selected_config = None


# 全局配置服务实例
config_service = ConfigService()