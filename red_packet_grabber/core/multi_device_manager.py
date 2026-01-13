"""
多设备管理器模块
支持同时管理多个设备，实现多设备并发抢红包
"""

import time
import threading
import queue
from typing import Dict, List, Optional, Any, Callable
from pathlib import Path
import yaml
from ..utils.logger import global_logger
from ..core.engine import Engine


class DeviceConfig:
    """设备配置类"""
    
    def __init__(
        self,
        device_id: str,
        config_path: Optional[str] = None,
        name: Optional[str] = None,
        enabled: bool = True
    ):
        """
        初始化设备配置
        
        Args:
            device_id: 设备ID
            config_path: 配置文件路径
            name: 设备名称
            enabled: 是否启用
        """
        self.device_id = device_id
        self.config_path = config_path
        self.name = name or device_id
        self.enabled = enabled
        
        # 运行时状态
        self.status = "idle"  # idle, starting, running, stopping, stopped, error
        self.engine: Optional[Engine] = None
        self.start_time: Optional[float] = None
        self.error_message: Optional[str] = None
        
        # 统计信息
        self.total_grabbed = 0
        self.last_grab_time: Optional[float] = None


class MultiDeviceManager:
    """多设备管理器"""
    
    def __init__(self, config_file: Optional[str] = None):
        """
        初始化多设备管理器
        
        Args:
            config_file: 多设备配置文件路径
        """
        self.logger = global_logger.get_logger()
        self.config_file = config_file
        
        # 设备列表
        self._devices: Dict[str, DeviceConfig] = {}
        
        # 运行控制
        self._running = False
        self._stop_event = threading.Event()
        
        # 事件队列（用于设备间通信）
        self._event_queue = queue.Queue()
        
        # 回调函数
        self._on_device_status_change: Optional[Callable] = None
        self._on_packet_grabbed: Optional[Callable] = None
        
        # 全局统计
        self._global_start_time = 0.0
        self._global_total_grabbed = 0
        
        # 线程
        self._monitor_thread: Optional[threading.Thread] = None
        
        if config_file:
            self._load_config(config_file)
        
        self.logger.info("多设备管理器初始化完成")
    
    def _load_config(self, config_file: str) -> None:
        """
        加载多设备配置文件
        
        Args:
            config_file: 配置文件路径
        """
        try:
            config_path = Path(config_file)
            if not config_path.exists():
                self.logger.error(f"配置文件不存在: {config_file}")
                return
            
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # 加载设备列表
            devices_config = config.get('devices', [])
            for device_config in devices_config:
                self.add_device(
                    device_id=device_config.get('device_id'),
                    config_path=device_config.get('config_path'),
                    name=device_config.get('name'),
                    enabled=device_config.get('enabled', True)
                )
            
            self.logger.info(f"从配置文件加载了 {len(devices_config)} 个设备")
            
        except Exception as e:
            self.logger.error(f"加载配置文件失败: {e}")
    
    def add_device(
        self,
        device_id: str,
        config_path: Optional[str] = None,
        name: Optional[str] = None,
        enabled: bool = True
    ) -> DeviceConfig:
        """
        添加设备
        
        Args:
            device_id: 设备ID
            config_path: 配置文件路径
            name: 设备名称
            enabled: 是否启用
            
        Returns:
            设备配置对象
        """
        if device_id in self._devices:
            self.logger.warning(f"设备 {device_id} 已存在，跳过添加")
            return self._devices[device_id]
        
        device = DeviceConfig(
            device_id=device_id,
            config_path=config_path,
            name=name,
            enabled=enabled
        )
        
        self._devices[device_id] = device
        self.logger.info(f"已添加设备: {device.name} ({device_id})")
        
        return device
    
    def remove_device(self, device_id: str) -> bool:
        """
        移除设备
        
        Args:
            device_id: 设备ID
            
        Returns:
            是否成功移除
        """
        if device_id not in self._devices:
            self.logger.warning(f"设备 {device_id} 不存在")
            return False
        
        device = self._devices[device_id]
        
        # 如果设备正在运行，先停止
        if device.status == "running":
            self.stop_device(device_id)
        
        del self._devices[device_id]
        self.logger.info(f"已移除设备: {device.name} ({device_id})")
        
        return True
    
    def start_device(self, device_id: str) -> bool:
        """
        启动单个设备
        
        Args:
            device_id: 设备ID
            
        Returns:
            是否成功启动
        """
        if device_id not in self._devices:
            self.logger.error(f"设备 {device_id} 不存在")
            return False
        
        device = self._devices[device_id]
        
        if not device.enabled:
            self.logger.warning(f"设备 {device.name} 未启用")
            return False
        
        if device.status in ["running", "starting"]:
            self.logger.warning(f"设备 {device.name} 已在运行")
            return False
        
        try:
            self.logger.info(f"正在启动设备: {device.name} ({device_id})")
            device.status = "starting"
            device.error_message = None
            
            # 创建引擎实例
            if device.config_path:
                engine = Engine(device.config_path)
            else:
                # 创建临时配置
                engine = Engine(self._create_temp_config(device_id))
            
            # 覆盖设备ID
            engine.config['device']['device_id'] = device_id
            
            # 启动引擎
            if not engine.start():
                device.status = "error"
                device.error_message = "引擎启动失败"
                self.logger.error(f"设备 {device.name} 启动失败")
                return False
            
            device.engine = engine
            device.status = "running"
            device.start_time = time.time()
            
            # 触发状态变化回调
            if self._on_device_status_change:
                self._on_device_status_change(device_id, "running")
            
            self.logger.info(f"设备 {device.name} 启动成功")
            return True
            
        except Exception as e:
            device.status = "error"
            device.error_message = str(e)
            self.logger.error(f"设备 {device.name} 启动异常: {e}")
            
            if self._on_device_status_change:
                self._on_device_status_change(device_id, "error")
            
            return False
    
    def stop_device(self, device_id: str) -> bool:
        """
        停止单个设备
        
        Args:
            device_id: 设备ID
            
        Returns:
            是否成功停止
        """
        if device_id not in self._devices:
            self.logger.error(f"设备 {device_id} 不存在")
            return False
        
        device = self._devices[device_id]
        
        if device.status in ["idle", "stopped", "error"]:
            self.logger.warning(f"设备 {device.name} 未在运行")
            return False
        
        try:
            self.logger.info(f"正在停止设备: {device.name} ({device_id})")
            device.status = "stopping"
            
            # 停止引擎
            if device.engine:
                device.engine.stop()
            
            device.status = "stopped"
            
            # 触发状态变化回调
            if self._on_device_status_change:
                self._on_device_status_change(device_id, "stopped")
            
            self.logger.info(f"设备 {device.name} 已停止")
            return True
            
        except Exception as e:
            device.status = "error"
            device.error_message = str(e)
            self.logger.error(f"设备 {device.name} 停止异常: {e}")
            return False
    
    def start_all(self) -> Dict[str, bool]:
        """
        启动所有启用的设备
        
        Returns:
            {device_id: 是否成功启动}
        """
        self._running = True
        self._global_start_time = time.time()
        self._stop_event.clear()
        
        results = {}
        
        # 启动所有启用的设备
        for device_id, device in self._devices.items():
            if device.enabled:
                results[device_id] = self.start_device(device_id)
        
        # 启动监控线程
        self._start_monitor_thread()
        
        return results
    
    def stop_all(self) -> None:
        """停止所有设备"""
        self.logger.info("正在停止所有设备...")
        self._running = False
        self._stop_event.set()
        
        # 停止监控线程
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5)
            self._monitor_thread = None
        
        # 停止所有设备
        for device_id in list(self._devices.keys()):
            self.stop_device(device_id)
        
        self.logger.info("所有设备已停止")
    
    def _start_monitor_thread(self) -> None:
        """启动监控线程"""
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True
        )
        self._monitor_thread.start()
        self.logger.info("多设备监控线程已启动")
    
    def _monitor_loop(self) -> None:
        """监控循环"""
        self.logger.info("多设备监控循环已开始")
        
        while self._running and not self._stop_event.is_set():
            try:
                # 更新设备统计信息
                self._update_statistics()
                
                # 检查设备健康状态
                self._check_device_health()
                
                # 处理事件队列
                self._process_events()
                
                # 等待下一次检查
                time.sleep(5.0)
                
            except Exception as e:
                self.logger.error(f"监控循环异常: {e}")
                time.sleep(1.0)
        
        self.logger.info("多设备监控循环已结束")
    
    def _update_statistics(self) -> None:
        """更新统计信息"""
        self._global_total_grabbed = 0
        
        for device_id, device in self._devices.items():
            if device.engine and device.status == "running":
                try:
                    status = device.engine.get_status()
                    device.total_grabbed = status.get('total_grabbed', 0)
                    self._global_total_grabbed += device.total_grabbed
                except Exception as e:
                    self.logger.warning(f"获取设备 {device.name} 统计信息失败: {e}")
    
    def _check_device_health(self) -> None:
        """检查设备健康状态"""
        for device_id, device in self._devices.items():
            if device.status == "running" and device.engine:
                try:
                    # 检查设备连接状态
                    status = device.engine.get_status()
                    if not status.get('device_connected', False):
                        self.logger.warning(f"设备 {device.name} 连接断开，尝试恢复...")
                        device.engine.recover()
                        
                except Exception as e:
                    self.logger.error(f"检查设备 {device.name} 健康状态失败: {e}")
    
    def _process_events(self) -> None:
        """处理事件队列"""
        while not self._event_queue.empty():
            try:
                event = self._event_queue.get_nowait()
                
                if event['type'] == 'packet_grabbed':
                    device_id = event['device_id']
                    if self._on_packet_grabbed:
                        self._on_packet_grabbed(device_id, event)
                
            except queue.Empty:
                break
            except Exception as e:
                self.logger.error(f"处理事件失败: {e}")
    
    def _create_temp_config(self, device_id: str) -> str:
        """
        创建临时配置文件
        
        Args:
            device_id: 设备ID
            
        Returns:
            临时配置文件路径
        """
        import tempfile
        
        # 创建临时文件
        temp_fd, temp_path = tempfile.mkstemp(suffix='.yaml', text=True)
        
        # 基础配置
        config = {
            'device': {
                'device_id': device_id,
                'max_reconnect': 5,
                'connect_timeout': 10
            },
            'monitor': {
                'enable_notification': True,
                'enable_screen_scan': True,
                'scan_interval': 0.1,
                'dedup_window': 2.0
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
                'packet_template': 'red_packet_grabber/templates/packet_icon.png',
                'open_button_template': 'red_packet_grabber/templates/open_button.png',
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
                    'enabled': True
                },
                'file': {
                    'enabled': False
                }
            }
        }
        
        # 写入临时文件
        import os
        with os.fdopen(temp_fd, 'w', encoding='utf-8') as f:
            yaml.dump(config, f)
        
        return temp_path
    
    def get_device_status(self, device_id: str) -> Optional[Dict[str, Any]]:
        """
        获取设备状态
        
        Args:
            device_id: 设备ID
            
        Returns:
            设备状态字典
        """
        if device_id not in self._devices:
            return None
        
        device = self._devices[device_id]
        
        status = {
            'device_id': device_id,
            'name': device.name,
            'enabled': device.enabled,
            'status': device.status,
            'total_grabbed': device.total_grabbed,
            'error_message': device.error_message
        }
        
        if device.start_time:
            status['running_time'] = time.time() - device.start_time
        
        if device.engine:
            try:
                engine_status = device.engine.get_status()
                status.update(engine_status)
            except Exception as e:
                self.logger.warning(f"获取引擎状态失败: {e}")
        
        return status
    
    def get_all_status(self) -> Dict[str, Any]:
        """
        获取所有设备状态
        
        Returns:
            所有设备状态字典
        """
        devices_status = {}
        
        for device_id in self._devices:
            devices_status[device_id] = self.get_device_status(device_id)
        
        return {
            'running': self._running,
            'global_start_time': self._global_start_time,
            'global_running_time': time.time() - self._global_start_time if self._global_start_time > 0 else 0,
            'global_total_grabbed': self._global_total_grabbed,
            'total_devices': len(self._devices),
            'enabled_devices': sum(1 for d in self._devices.values() if d.enabled),
            'running_devices': sum(1 for d in self._devices.values() if d.status == 'running'),
            'devices': devices_status
        }
    
    def set_status_change_callback(self, callback: Callable) -> None:
        """
        设置设备状态变化回调
        
        Args:
            callback: 回调函数 (device_id: str, status: str)
        """
        self._on_device_status_change = callback
    
    def set_packet_grabbed_callback(self, callback: Callable) -> None:
        """
        设置抢红包成功回调
        
        Args:
            callback: 回调函数 (device_id: str, event_info: Dict)
        """
        self._on_packet_grabbed = callback
    
    def enable_device(self, device_id: str) -> bool:
        """
        启用设备
        
        Args:
            device_id: 设备ID
            
        Returns:
            是否成功
        """
        if device_id not in self._devices:
            return False
        
        self._devices[device_id].enabled = True
        self.logger.info(f"设备 {device_id} 已启用")
        return True
    
    def disable_device(self, device_id: str) -> bool:
        """
        禁用设备
        
        Args:
            device_id: 设备ID
            
        Returns:
            是否成功
        """
        if device_id not in self._devices:
            return False
        
        device = self._devices[device_id]
        device.enabled = False
        
        # 如果正在运行，停止它
        if device.status == "running":
            self.stop_device(device_id)
        
        self.logger.info(f"设备 {device_id} 已禁用")
        return True
    
    def wait(self) -> None:
        """等待所有设备运行"""
        while self._running and not self._stop_event.is_set():
            time.sleep(1)
    
    def is_running(self) -> bool:
        """
        检查是否在运行
        
        Returns:
            是否在运行
        """
        return self._running
