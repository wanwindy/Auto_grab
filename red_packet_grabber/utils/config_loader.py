"""
配置加载器模块
实现 YAML 配置文件的加载、解析和验证功能
"""

import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from .logger import global_logger


class ConfigLoader:
    """配置加载器"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置加载器
        
        Args:
            config_path: 配置文件路径，默认为 config.yaml
        """
        self.config_path = Path(config_path) if config_path else Path(__file__).parent.parent / 'config.yaml'
        self.config: Dict[str, Any] = {}
        self.logger = global_logger.get_logger()
        
    def load(self) -> Dict[str, Any]:
        """
        加载配置文件
        
        Returns:
            配置字典
            
        Raises:
            FileNotFoundError: 配置文件不存在
            yaml.YAMLError: YAML 解析错误
        """
        if not self.config_path.exists():
            self.logger.error(f"配置文件不存在: {self.config_path}")
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f)
            
            self.config = self._apply_defaults(self.config)
            self._validate()
            
            self.logger.info(f"配置文件加载成功: {self.config_path}")
            return self.config
            
        except yaml.YAMLError as e:
            self.logger.error(f"YAML解析错误: {e}")
            raise
        except Exception as e:
            self.logger.error(f"加载配置文件失败: {e}")
            raise
    
    def _apply_defaults(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        应用默认配置
        
        Args:
            config: 配置字典
            
        Returns:
            应用默认值后的配置字典
        """
        defaults = {
            'device': {
                'device_id': '',
                'max_reconnect': 5,
                'connect_timeout': 10
            },
            'monitor': {
                'enable_notification': True,
                'enable_screen_scan': True,
                'scan_interval': 0.1,
                'dedup_window': 2.0,
                'check_interval': 0.5,
                'adaptive_scan': True
            },
            'accessibility_monitor': {
                'enable': True,
                'package_name': 'com.wangba.wbclient',
                'packet_keywords': ['红包', '领取'],
                'button_keywords': ['开', '打开'],
                'check_interval': 1.0,
                'fallback_to_scan': True,
                'min_event_interval': 0.1
            },
            'image': {
                'packet_template': 'templates/packet_icon.png',
                'open_button_template': 'templates/open_button.png',
                'match_threshold': 0.8,
                'open_button_threshold': 0.85,
                'enable_multi_scale': True,
                'scale_factors': [0.8, 1.0, 1.2]
            },
            'coordinates': {
                'packet_fallback': {
                    'enabled': True,
                    'x': 540,
                    'y': 960
                },
                'open_button_fallback': {
                    'enabled': True,
                    'x': 540,
                    'y': 1400
                },
                'click_offset': {
                    'x': 0,
                    'y': 0
                }
            },
            'performance': {
                'use_fast_click': True,
                'max_workers': 4,
                'preload_images': True,
                'screenshot_cache_size': 3,
                'image_match_timeout': 500,
                'operation_timeout': 5
            },
            'logging': {
                'level': 'INFO',
                'console': {
                    'enabled': True,
                    'format': "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
                },
                'file': {
                    'enabled': True,
                    'path': 'logs/red_packet_grabber_{time:YYYY-MM-DD}.log',
                    'rotation': '1 day',
                    'retention': '7 days',
                    'format': "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
                },
                'log_image_match': False
            }
        }
        
        # 递归合并默认值到配置中
        return self._deep_merge(defaults, config)
    
    def _deep_merge(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """
        深度合并两个字典
        
        Args:
            base: 基础字典（默认值）
            override: 覆盖字典（用户配置）
            
        Returns:
            合并后的字典
        """
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        return result
    
    def _validate(self) -> None:
        """
        验证配置参数的有效性
        
        Raises:
            ValueError: 配置参数无效
        """
        # 验证设备配置
        if self.config.get('device', {}).get('device_id') == '':
            self.logger.warning("设备ID为空，请配置有效的设备ID")
        
        # 验证监测配置
        scan_interval = self.config.get('monitor', {}).get('scan_interval', 0.1)
        if not 0.01 <= scan_interval <= 10.0:
            raise ValueError(f"扫描间隔必须在 0.01-10.0 秒之间，当前值: {scan_interval}")
        
        # 验证图像配置
        match_threshold = self.config.get('image', {}).get('match_threshold', 0.8)
        if not 0.0 <= match_threshold <= 1.0:
            raise ValueError(f"匹配阈值必须在 0.0-1.0 之间，当前值: {match_threshold}")
        
        # 验证性能配置
        max_workers = self.config.get('performance', {}).get('max_workers', 4)
        if not 1 <= max_workers <= 32:
            raise ValueError(f"最大工作线程数必须在 1-32 之间，当前值: {max_workers}")
        
        # 验证日志配置
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        log_level = self.config.get('logging', {}).get('level', 'INFO').upper()
        if log_level not in valid_levels:
            raise ValueError(f"日志级别必须是 {valid_levels} 之一，当前值: {log_level}")
        
        # 验证无障碍监听配置
        check_interval = self.config.get('accessibility_monitor', {}).get('check_interval', 1.0)
        if not 0.1 <= check_interval <= 10.0:
            raise ValueError(f"无障碍检查间隔必须在 0.1-10.0 秒之间，当前值: {check_interval}")
        
        min_event_interval = self.config.get('accessibility_monitor', {}).get('min_event_interval', 0.1)
        if not 0.01 <= min_event_interval <= 5.0:
            raise ValueError(f"最小事件间隔必须在 0.01-5.0 秒之间，当前值: {min_event_interval}")
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        获取配置项
        
        Args:
            key_path: 配置项路径，用点号分隔，如 'device.device_id'
            default: 默认值
            
        Returns:
            配置值
        """
        keys = key_path.split('.')
        value = self.config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_device_config(self) -> Dict[str, Any]:
        """获取设备配置"""
        return self.config.get('device', {})
    
    def get_monitor_config(self) -> Dict[str, Any]:
        """获取监测配置"""
        return self.config.get('monitor', {})
    
    def get_image_config(self) -> Dict[str, Any]:
        """获取图像配置"""
        return self.config.get('image', {})
    
    def get_coordinates_config(self) -> Dict[str, Any]:
        """获取坐标配置"""
        return self.config.get('coordinates', {})
    
    def get_performance_config(self) -> Dict[str, Any]:
        """获取性能配置"""
        return self.config.get('performance', {})
    
    def get_logging_config(self) -> Dict[str, Any]:
        """获取日志配置"""
        return self.config.get('logging', {})
    
    def get_accessibility_monitor_config(self) -> Dict[str, Any]:
        """获取无障碍监听配置"""
        return self.config.get('accessibility_monitor', {})