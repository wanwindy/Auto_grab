"""
日志模块
基于 loguru 实现日志记录功能，支持控制台输出和文件保存
"""

import sys
from pathlib import Path
from loguru import logger
from typing import Optional, Dict, Any


class Logger:
    """日志管理器"""
    
    _instance: Optional['Logger'] = None
    _initialized: bool = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """初始化日志管理器"""
        if self._initialized:
            return
            
        self._initialized = True
        logger.remove()  # 移除默认的 handler
        
    def setup(
        self,
        config: Dict[str, Any]
    ) -> None:
        """
        配置日志系统
        
        Args:
            config: 日志配置字典
        """
        # 获取日志配置
        level = config.get('level', 'INFO').upper()
        
        # 过滤敏感信息的格式化函数
        def filter_sensitive(message):
            sensitive_patterns = ['serial', 'android_id', 'imei', 'mac']
            import re
            for pattern in sensitive_patterns:
                message = re.sub(f'{pattern}["\']?\s*[:=]\s*["\']?[^"\']+', f'{pattern}=***', message, flags=re.IGNORECASE)
            return message
        
        # 控制台输出
        console_config = config.get('console', {})
        if console_config.get('enabled', True):
            console_format = console_config.get(
                'format',
                "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
            )
            logger.add(
                sys.stdout,
                format=console_format,
                level=level,
                colorize=True,
                filter=lambda record: filter_sensitive(record["message"])
            )
        
        # 文件输出
        file_config = config.get('file', {})
        if file_config.get('enabled', True):
            file_path = Path(file_config.get('path', 'logs/red_packet_grabber_{time:YYYY-MM-DD}.log'))
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_format = file_config.get(
                'format',
                "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
            )
            rotation = file_config.get('rotation', '1 day')
            retention = file_config.get('retention', '7 days')
            
            logger.add(
                file_path,
                format=file_format,
                level=level,
                rotation=rotation,
                retention=retention,
                encoding='utf-8',
                filter=lambda record: filter_sensitive(record["message"])
            )
    
    def get_logger(self):
        """
        获取 logger 实例
        
        Returns:
            loguru.Logger 实例
        """
        return logger


# 全局日志实例
global_logger = Logger()