"""
红包监测模块
集成通知监听器和屏幕监视器，支持双模式并行监测，实现事件过滤和去重逻辑
"""

import time
import threading
from typing import Callable, Optional, Dict, Any
from .notification_listener import NotificationListener
from .screen_monitor import ScreenMonitor
from ..utils.logger import global_logger


class Monitor:
    """红包监测器"""
    
    def __init__(
        self,
        notification_listener: NotificationListener,
        screen_monitor: ScreenMonitor,
        config: Dict[str, Any]
    ):
        """
        初始化红包监测器
        
        Args:
            notification_listener: 通知监听器实例
            screen_monitor: 屏幕监视器实例
            config: 监测配置字典
        """
        self.notification_listener = notification_listener
        self.screen_monitor = screen_monitor
        self.config = config
        self.logger = global_logger.get_logger()
        
        self._running = False
        self._callback: Optional[Callable] = None
        
        # 监控模式配置
        self.enable_notification = config.get('enable_notification', True)
        self.enable_screen_scan = config.get('enable_screen_scan', True)
        
        # 去重时间窗口（秒）
        self.dedup_window = config.get('dedup_window', 2.0)
        
        # 事件缓存
        self._event_cache: list = []
        self._max_cache_size = 50
        
        # 事件计数器
        self._event_counter = 0
        
        # 统计信息
        self._notification_events = 0
        self._screen_scan_events = 0
        self._dedup_events = 0
        self._total_events = 0
        self._start_time = 0.0
    
    def start(self, callback: Callable) -> bool:
        """
        启动红包监测
        
        Args:
            callback: 红包事件回调函数，接收event_info参数
            
        Returns:
            是否成功启动
        """
        if self._running:
            self.logger.warning("红包监测器已在运行")
            return False
        
        self._callback = callback
        self._running = True
        self._start_time = time.time()
        
        # 启动通知监听
        if self.enable_notification:
            success = self.notification_listener.start(self._on_notification_event)
            if success:
                self.logger.info("通知监听已启动")
            else:
                self.logger.error("通知监听启动失败")
        else:
            self.logger.info("通知监听已禁用")
        
        # 启动屏幕扫描
        if self.enable_screen_scan:
            success = self.screen_monitor.start(self._on_screen_scan_event)
            if success:
                self.logger.info("屏幕扫描已启动")
            else:
                self.logger.error("屏幕扫描启动失败")
        else:
            self.logger.info("屏幕扫描已禁用")
        
        if not self.enable_notification and not self.enable_screen_scan:
            self.logger.error("至少需要启用一种监测模式（通知监听或屏幕扫描）")
            self._running = False
            # 清理已启动的资源
            if self.enable_notification:
                try:
                    self.notification_listener.stop()
                except Exception as e:
                    self.logger.error(f"停止通知监听器失败: {e}")
            if self.enable_screen_scan:
                try:
                    self.screen_monitor.stop()
                except Exception as e:
                    self.logger.error(f"停止屏幕监视器失败: {e}")
            return False
        
        self.logger.info("红包监测器已启动")
        return True
    
    def stop(self) -> None:
        """停止红包监测"""
        if not self._running:
            return
        
        self._running = False
        
        # 停止通知监听
        if self.enable_notification:
            self.notification_listener.stop()
        
        # 停止屏幕扫描
        if self.enable_screen_scan:
            self.screen_monitor.stop()
        
        # 输出统计信息
        elapsed = time.time() - self._start_time
        self.logger.info(
            f"红包监测器已停止，总事件: {self._total_events}, "
            f"通知事件: {self._notification_events}, "
            f"扫描事件: {self._screen_scan_events}, "
            f"去重事件: {self._dedup_events}, "
            f"运行时间: {elapsed:.1f}秒"
        )
    
    def _on_notification_event(self, event_info: Dict[str, Any]) -> None:
        """
        处理通知事件
        
        Args:
            event_info: 通知事件信息
        """
        self._notification_events += 1
        
        # 创建统一事件格式
        unified_event = {
            'source': 'notification',
            'original_event': event_info,
            'timestamp': event_info.get('timestamp', time.time())
        }
        
        self.logger.debug(f"收到通知事件: {event_info.get('notification', {}).get('title', '')}")
        
        # 触发事件处理
        self._handle_event(unified_event)
    
    def _on_screen_scan_event(self, event_info: Dict[str, Any]) -> None:
        """
        处理屏幕扫描事件
        
        Args:
            event_info: 扫描事件信息
        """
        self._screen_scan_events += 1
        
        # 创建统一事件格式
        unified_event = {
            'source': 'screen_scan',
            'position': event_info.get('position'),
            'timestamp': event_info.get('timestamp', time.time()),
            'scan_count': event_info.get('scan_count', 0)
        }
        
        self.logger.debug(f"收到扫描事件: 位置{event_info.get('position')}")
        
        # 触发事件处理
        self._handle_event(unified_event)
    
    def _handle_event(self, event: Dict[str, Any]) -> None:
        """
        处理红包事件（去重和过滤）
        
        Args:
            event: 事件信息
        """
        current_time = time.time()
        
        # 检查是否为重复事件
        if self._is_duplicate_event(event, current_time):
            self._dedup_events += 1
            self.logger.debug(f"忽略重复事件，来源: {event['source']}")
            return
        
        # 添加到缓存
        self._add_to_cache(event, current_time)
        
        # 增加事件计数器
        self._event_counter += 1
        self._total_events += 1
        
        self.logger.info(f"触发红包事件 #{self._event_counter}, 来源: {event['source']}")
        
        # 触发自定义回调
        if self._callback:
            try:
                callback_event = {
                    'event_id': self._event_counter,
                    'source': event['source'],
                    'timestamp': event['timestamp'],
                    'original_event': event.get('original_event', event)
                }
                
                if 'position' in event:
                    callback_event['position'] = event['position']
                
                self._callback(callback_event)
                
            except Exception as e:
                self.logger.error(f"回调函数执行失败: {e}")
    
    def _is_duplicate_event(self, event: Dict[str, Any], current_time: float) -> bool:
        """
        检查是否为重复事件
        
        Args:
            event: 待检查的事件
            current_time: 当前时间戳
            
        Returns:
            是否为重复事件
        """
        for cached_event in self._event_cache:
            # 如果事件类型相同且时间间隔小于去重窗口，认为是重复事件
            if cached_event['source'] == event['source']:
                if current_time - cached_event['timestamp'] < self.dedup_window:
                    return True
        
        return False
    
    def _add_to_cache(self, event: Dict[str, Any], current_time: float) -> None:
        """
        添加事件到缓存
        
        Args:
            event: 事件信息
            current_time: 当前时间戳
        """
        cache_entry = {
            'source': event['source'],
            'timestamp': event['timestamp']
        }
        
        if 'position' in event:
            cache_entry['position'] = event['position']
        
        self._event_cache.append(cache_entry)
        
        # 清理过期事件
        self._clean_cache(current_time)
        
        # 限制缓存大小
        if len(self._event_cache) > self._max_cache_size:
            self._event_cache = self._event_cache[-self._max_cache_size:]
    
    def _clean_cache(self, current_time: float) -> None:
        """
        清理过期的事件缓存
        
        Args:
            current_time: 当前时间戳
        """
        self._event_cache = [
            event for event in self._event_cache
            if current_time - event['timestamp'] < self.dedup_window * 2
        ]
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        elapsed = time.time() - self._start_time if self._start_time > 0 else 0
        
        return {
            'total_events': self._total_events,
            'notification_events': self._notification_events,
            'screen_scan_events': self._screen_scan_events,
            'dedup_events': self._dedup_events,
            'unique_events': self._total_events - self._dedup_events,
            'event_id': self._event_counter,
            'elapsed_time': elapsed,
            'event_rate': self._total_events / elapsed if elapsed > 0 else 0
        }
    
    def get_cache_info(self) -> Dict[str, Any]:
        """
        获取缓存信息
        
        Returns:
            缓存信息字典
        """
        return {
            'cache_size': len(self._event_cache),
            'max_cache_size': self._max_cache_size,
            'dedup_window': self.dedup_window
        }
    
    def reset_statistics(self) -> None:
        """重置统计信息"""
        self._event_counter = 0
        self._notification_events = 0
        self._screen_scan_events = 0
        self._dedup_events = 0
        self._total_events = 0
        self._start_time = time.time()
        self._event_cache.clear()
        self.logger.info("统计信息已重置")
    
    def clear_cache(self) -> None:
        """清空事件缓存"""
        self._event_cache.clear()
        self.logger.debug("事件缓存已清空")
    
    def is_running(self) -> bool:
        """
        检查是否正在运行
        
        Returns:
            是否正在运行
        """
        return self._running