"""
配置管理模块
负责读取和管理配置文件
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any


class Config:
    """配置管理类"""
    
    def __init__(self, config_path: str = None):
        """
        初始化配置
        
        Args:
            config_path: 配置文件路径，默认为 config/config.yaml
        """
        if config_path is None:
            # 获取项目根目录
            self.root_dir = Path(__file__).parent.parent
            config_path = self.root_dir / "config" / "config.yaml"
        else:
            config_path = Path(config_path)
            self.root_dir = config_path.parent.parent
            
        self.config_path = config_path
        self.config = self._load_config()
        self._resolve_env_vars()
        
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")
        except yaml.YAMLError as e:
            raise ValueError(f"配置文件格式错误: {e}")
    
    def _resolve_env_vars(self):
        """解析环境变量"""
        # 解析 API Key
        api_key = self.config['ai']['api_key']
        if api_key.startswith('${') and api_key.endswith('}'):
            env_var = api_key[2:-1]
            self.config['ai']['api_key'] = os.getenv(env_var, '')
    
    def get(self, key: str, default=None):
        """
        获取配置项
        
        Args:
            key: 配置键，支持点号分隔的多级键，如 'ai.model'
            default: 默认值
            
        Returns:
            配置值
        """
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_path(self, path_key: str) -> Path:
        """
        获取路径配置并转换为绝对路径
        
        Args:
            path_key: 路径配置键，如 'templates', 'inputs'
            
        Returns:
            绝对路径
        """
        relative_path = self.config['paths'].get(path_key, f'./{path_key}')
        return (self.root_dir / relative_path).resolve()
    
    @property
    def ai_config(self) -> Dict[str, Any]:
        """获取 AI 配置"""
        return self.config.get('ai', {})
    
    @property
    def log_config(self) -> Dict[str, Any]:
        """获取日志配置"""
        return self.config.get('log', {})
    
    @property
    def paths_config(self) -> Dict[str, Path]:
        """获取所有路径配置"""
        return {
            key: self.get_path(key)
            for key in self.config.get('paths', {}).keys()
        }
    
    @property
    def rag_config(self) -> Dict[str, Any]:
        """获取 RAG 配置"""
        return self.config.get('rag', {})


if __name__ == '__main__':
    # 测试配置加载
    config = Config()
    print("AI 配置:", config.ai_config)
    print("日志配置:", config.log_config)
    print("路径配置:", config.paths_config)
