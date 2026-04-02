# src/config_selector/config_scanner.py
import os
import yaml
from typing import List, Dict, Optional
from pathlib import Path
from loguru import logger
from engine_utils.directory_info import DirectoryInfo


class ConfigScanner:
    def __init__(self, config_dir: str = None):
        if config_dir is None:
            config_dir = os.path.join(DirectoryInfo.get_project_dir(), "config")
        self.config_dir = config_dir
    
    def scan_configs(self) -> List[Dict[str, str]]:
        """扫描所有可用的配置文件"""
        configs = []
        if not os.path.exists(self.config_dir):
            logger.warning(f"Config directory does not exist: {self.config_dir}")
            return configs
            
        for file_name in os.listdir(self.config_dir):
            if file_name.endswith('.yaml') or file_name.endswith('.yml'):
                file_path = os.path.join(self.config_dir, file_name)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        config_data = yaml.safe_load(f)
                    
                    # 提取配置描述信息
                    description = self._extract_description(config_data, file_name)
                    
                    configs.append({
                        'name': file_name,
                        'path': file_path,
                        'display_name': self._get_display_name(file_name),
                        'description': description,
                        'features': self._extract_features(config_data)
                    })
                except Exception as e:
                    logger.error(f"Error parsing config file {file_name}: {e}")
        
        return configs
    
    def _get_display_name(self, file_name: str) -> str:
        """从文件名生成显示名称"""
        # 移除扩展名并美化名称
        name = file_name.replace('.yaml', '').replace('.yml', '')
        # 替换下划线为空格并首字母大写
        name = name.replace('_', ' ').replace('-', ' ').title()
        return name
    
    def _extract_description(self, config_data: dict, file_name: str) -> str:
        """从配置文件中提取描述信息"""
        # 尝试从注释或其他字段中提取描述
        # 如果没有专门的描述字段，使用文件名作为描述
        return f"Configuration for {file_name}"
    
    def _extract_features(self, config_data: dict) -> List[str]:
        """提取配置文件的主要功能特征"""
        features = []
        if 'LLM' in config_data:
            llm_module = config_data['LLM'].get('module', '')
            features.append(llm_module.split('/')[-1])
        if 'TTS' in config_data:
            tts_module = config_data['TTS'].get('module', '')
            features.append(tts_module.split('/')[-1])
        if 'Avatar' in config_data:
            avatar_module = config_data['Avatar'].get('module', '')
            features.append(avatar_module.split('/')[-1])
        return features


# 全局配置扫描器实例
config_scanner = ConfigScanner()