"""
核心引擎模块
实现主控制逻辑，管理设备连接、监测模块和自动化模块，协调多线程任务执行
"""

import time
import signal
import threading
from typing import Dict, Any, Optional
from ..utils.logger import global_logger
from ..utils.config_loader import ConfigLoader
from ..utils.adb_helper import ADBHelper
from ..utils.image_matcher import ImageMatcher
from ..utils.performance import ThreadPoolManager, PerformanceMonitor
from .monitor import Monitor
from .automation import Automation
from .accessibility_watcher import AccessibilityWatcher


class Engine:
    """核心引擎"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化核心引擎
        
        Args:
            config_path: 配置文件路径
        """
        self.logger = global_logger.get_logger()
        
        # 加载配置
        self.config_loader = ConfigLoader(config_path)
        self.config = self.config_loader.load()
        
        # 初始化日志
        logging_config = self.config_loader.get_logging_config()
        global_logger.setup(logging_config)
        
        # 初始化组件
        self.device = None
        self.image_matcher = None
        self.monitor = None
        self.automation = None
        self.accessibility_watcher = None
        self.thread_pool = None
        self.performance_monitor = None
        
        # 运行状态
        self._running = False
        self._stop_event = threading.Event()
        
        # 统计信息
        self._start_time = 0.0
        self._total_grabbed = 0
        self._use_accessibility = False  # 是否使用无障碍模式
        
        self.logger.info("核心引擎初始化完成")
    
    def start(self) -> bool:
        """
        启动引擎
        
        Returns:
            是否成功启动
        """
        if self._running:
            self.logger.warning("引擎已在运行")
            return False
        
        self.logger.info("正在启动核心引擎...")
        self._start_time = time.time()
        self._stop_event.clear()
        
        try:
            # 初始化 ADB 辅助工具
            device_config = self.config_loader.get_device_config()
            device_id = device_config.get('device_id', '')
            
            if not device_id:
                self.logger.error("设备ID未配置，请在 config.yaml 中设置 device_id")
                return False
            
            self.device = ADBHelper(device_id, device_config)
            
            if not self.device.connect():
                self.logger.error("设备连接失败")
                return False
            
            # 初始化图像匹配器
            image_config = self.config_loader.get_image_config()
            self.image_matcher = ImageMatcher(image_config)
            self.logger.info("图像匹配器初始化完成")
            
            # 初始化线程池
            performance_config = self.config_loader.get_performance_config()
            max_workers = performance_config.get('max_workers', 4)
            self.thread_pool = ThreadPoolManager(max_workers)
            self.logger.info(f"线程池已创建，最大工作线程数: {max_workers}")
            
            # 初始化性能监控器
            self.performance_monitor = PerformanceMonitor()
            
            # 初始化通知监听器
            from .notification_listener import NotificationListener
            self.notification_listener = NotificationListener(self.device, performance_config)
            self.logger.info("通知监听器初始化完成")
            
            # 初始化屏幕监视器
            from .screen_monitor import ScreenMonitor
            monitor_config = self.config_loader.get_monitor_config()
            self.screen_monitor = ScreenMonitor(self.device, self.image_matcher, monitor_config)
            self.logger.info("屏幕监视器初始化完成")
            
            # 初始化监测器
            self.monitor = Monitor(
                self.notification_listener,
                self.screen_monitor,
                monitor_config
            )
            self.logger.info("监测器初始化完成")
            
            # 初始化自动化操作器
            self.automation = Automation(
                self.device,
                self.image_matcher,
                self.config
            )
            self.logger.info("自动化操作器初始化完成")
            
            # 初始化无障碍监听器（极速模式）
            accessibility_config = self.config_loader.get_accessibility_monitor_config()
            if accessibility_config.get('enable', True):
                from .accessibility_watcher import AccessibilityWatcher
                self.accessibility_watcher = AccessibilityWatcher(self.device, self.config)
                self.logger.info("无障碍事件监听器初始化完成")
            
            # 启动监听（优先级：无障碍监听 > 通知监听 > 屏幕扫描）
            if self.accessibility_watcher:
                # 尝试启动无障碍监听
                if self._start_accessibility_watcher():
                    self._use_accessibility = True
                    self.logger.info("使用无障碍监听模式（极速模式，<20ms延迟）")
                else:
                    self.logger.warning("无障碍监听启动失败，降级到传统模式")
                    self._use_accessibility = False
                    self._fallback_to_traditional_monitor()
            else:
                # 无障碍未启用，直接使用传统模式
                self._use_accessibility = False
                self._fallback_to_traditional_monitor()
            
            self._running = True
            self.logger.info("核心引擎启动成功")
            
            return True
            
        except Exception as e:
            self.logger.error(f"启动引擎失败: {e}")
            self.cleanup()
            return False
    
    def stop(self) -> None:
        """停止引擎"""
        if not self._running:
            return
        
        self.logger.info("正在停止核心引擎...")
        self._running = False
        self._stop_event.set()
        
        # 停止无障碍监听器
        if self.accessibility_watcher:
            self.accessibility_watcher.stop()
        
        # 停止监测器
        if self.monitor:
            self.monitor.stop()
        
        # 关闭线程池
        if self.thread_pool:
            self.thread_pool.shutdown(wait=True)
        
        self.cleanup()
        
        elapsed = time.time() - self._start_time
        self.logger.info(
            f"核心引擎已停止，运行时间: {elapsed:.1f}秒， "
            f"成功抢红包: {self._total_grabbed}次"
        )
    
    def cleanup(self) -> None:
        """清理资源"""
        if self.device:
            self.device.disconnect()
        
        if self.automation:
            pass  # Automation 清理工作
        
        self.logger.info("资源清理完成")
    
    def _start_accessibility_watcher(self) -> bool:
        """
        启动无障碍监听器
        
        Returns:
            是否成功启动
        """
        try:
            # 设置错误回调函数
            self.accessibility_watcher.set_error_callback(self._on_accessibility_error)
            
            success = self.accessibility_watcher.start(self._on_accessibility_event)
            if success:
                self.logger.info("无障碍监听器启动成功")
                return True
            else:
                self.logger.warning("无障碍监听器启动失败")
                return False
        except Exception as e:
            self.logger.error(f"启动无障碍监听器异常: {e}")
            return False
    
    def _on_accessibility_error(self, error_type: str, error_message: str) -> None:
        """
        无障碍监听器错误回调（用于降级机制）
        
        Args:
            error_type: 错误类型
            error_message: 错误消息
        """
        self.logger.error(f"无障碍监听器错误: {error_type} - {error_message}")
        
        if not self._use_accessibility:
            return
        
        self.logger.warning("无障碍监听器发生严重错误，准备降级到传统模式")
        
        # 停止无障碍监听器
        if self.accessibility_watcher:
            try:
                self.accessibility_watcher.stop()
            except Exception as e:
                self.logger.error(f"停止无障碍监听器失败: {e}")
        
        # 降级到传统模式
        self._use_accessibility = False
        self._fallback_to_traditional_monitor()
        
        self.logger.info("已自动降级到传统监听模式")
    
    def _fallback_to_traditional_monitor(self) -> None:
        """降级到传统监听模式（通知监听 + 屏幕扫描）"""
        self.logger.info("启动传统监听模式（通知监听 + 屏幕扫描）")
        
        # 启动监测器
        if not self.monitor.start(self._on_red_packet_event):
            self.logger.error("传统监测器启动失败")
            raise RuntimeError("监测器启动失败")
        
        self.logger.info("传统监测器已启动")
    
    def _on_accessibility_event(self, event_info: Dict[str, Any]) -> None:
        """
        处理无障碍事件（极速模式）
        
        Args:
            event_info: 无障碍事件信息
        """
        event_id = event_info.get('event_id', 0)
        event_type = event_info.get('event_type', '')
        latency = event_info.get('latency', 0)
        
        self.logger.info(f"收到无障碍事件 #{event_id}，类型: {event_type}，延迟: {latency:.2f}ms")
        
        # 重置失败计数
        self._accessibility_failed_count = 0
        
        # 提交任务到线程池
        self.thread_pool.submit(
            self._grab_red_packet,
            event_info,
            callback=lambda result, error: self._on_grab_complete(event_id, result, error)
        )
    
    def _on_red_packet_event(self, event_info: Dict[str, Any]) -> None:
        """
        处理传统红包事件（通知监听或屏幕扫描）
        
        Args:
            event_info: 事件信息
        """
        event_id = event_info.get('event_id', 0)
        self.logger.info(f"收到红包事件 #{event_id}，来源: {event_info.get('source')}")
        
        # 提交任务到线程池
        self.thread_pool.submit(
            self._grab_red_packet,
            event_info,
            callback=lambda result, error: self._on_grab_complete(event_id, result, error)
        )
    
    def _grab_red_packet(self, event_info: Dict[str, Any]) -> bool:
        """
        抢红包（在单独线程中执行）
        
        Args:
            event_info: 事件信息
            
        Returns:
            是否成功
        """
        try:
            # 检查引擎是否还在运行
            if self._stop_event.is_set():
                return False
            
            # 执行抢红包流程
            success = self.automation.grab_red_packet(event_info)
            
            if success:
                self._total_grabbed += 1
            
            return success
            
        except Exception as e:
            self.logger.error(f"抢红包发生异常: {e}")
            return False
    
    def _on_grab_complete(self, event_id: int, result: bool, error: Optional[Exception]) -> None:
        """
        抢红包完成回调
        
        Args:
            event_id: 事件ID
            result: 执行结果
            error: 错误信息（如果有）
        """
        if error:
            self.logger.error(f"抢红包任务 #{event_id} 执行异常: {error}")
        elif result:
            self.logger.info(f"抢红包任务 #{event_id} 成功")
        else:
            self.logger.warning(f"抢红包任务 #{event_id} 失败")
    
    def recover(self) -> bool:
        """
        尝试从错误中恢复
        
        Returns:
            是否恢复成功
        """
        self.logger.info("尝试从错误中恢复...")
        
        try:
            # 检查设备连接
            if not self.device or not self.device.is_connected():
                self.logger.warning("设备连接断开，尝试重新连接...")
                
                if self.device and self.device.reconnect():
                    self.logger.info("设备重新连接成功")
                else:
                    self.logger.error("设备重新连接失败")
                    return False
            
            # 恢复无障碍监听（如果之前在使用）
            if self._use_accessibility and self.accessibility_watcher:
                if not self.accessibility_watcher.is_running():
                    self.logger.info("尝试重新启动无障碍监听器...")
                    if self.accessibility_watcher.start(self._on_accessibility_event):
                        self.logger.info("无障碍监听器重新启动成功")
                    else:
                        self.logger.warning("无障碍监听器重新启动失败，降级到传统模式")
                        self._use_accessibility = False
            
            # 恢复传统监测器
            if not self.monitor.is_running():
                self.logger.info("重新启动监测器...")
                self.monitor.start(self._on_red_packet_event)
            
            self.logger.info("恢复成功")
            return True
            
        except Exception as e:
            self.logger.error(f"恢复失败: {e}")
            return False
    
    def get_status(self) -> Dict[str, Any]:
        """
        获取引擎状态
        
        Returns:
            状态字典
        """
        status = {
            'running': self._running,
            'start_time': self._start_time,
            'elapsed_time': time.time() - self._start_time if self._start_time > 0 else 0,
            'total_grabbed': self._total_grabbed
        }
        
        # 添加设备状态
        if self.device:
            status['device_connected'] = self.device.is_connected()
            status['device_info'] = self.device.get_device_info()
        
        # 添加无障碍监听器统计
        if self.accessibility_watcher:
            status['accessibility_stats'] = self.accessibility_watcher.get_statistics()
            status['using_accessibility'] = self._use_accessibility
        
        # 添加监测器统计
        if self.monitor:
            status['monitor_stats'] = self.monitor.get_statistics()
        
        # 添加自动化统计
        if self.automation:
            status['automation_stats'] = self.automation.get_statistics()
        
        # 添加线程池状态
        if self.thread_pool:
            status['thread_pool'] = {
                'active_tasks': self.thread_pool.get_active_task_count(),
                'max_workers': self.thread_pool.max_workers
            }
        
        # 添加性能监控
        if self.performance_monitor:
            status['performance'] = self.performance_monitor.report()
        
        return status
    
    def is_running(self) -> bool:
        """
        检查引擎是否正在运行
        
        Returns:
            是否正在运行
        """
        return self._running
    
    def wait(self) -> None:
        """等待引擎运行结束"""
        while self._running and not self._stop_event.is_set():
            time.sleep(1)
            
            # 定期检查并尝试恢复
            if self._running and self.device and not self.device.is_connected():
                self.logger.warning("检测到设备断开，尝试恢复...")
                self.recover()