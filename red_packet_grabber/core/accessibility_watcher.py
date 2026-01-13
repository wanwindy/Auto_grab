"""
无障碍事件监听器模块
使用 uiautomator2 的 watcher 功能实现极速 UI 事件监听，无需截图和图像识别
"""

import time
import threading
from typing import Callable, Optional, Dict, Any, List
from ..utils.adb_helper import ADBHelper
from ..utils.logger import global_logger


class AccessibilityWatcher:
    """无障碍事件监听器"""
    
    def __init__(self, adb_helper: ADBHelper, config: Dict[str, Any]):
        """
        初始化无障碍事件监听器
        
        Args:
            adb_helper: ADB辅助工具实例
            config: 监听器配置字典
        """
        self.adb_helper = adb_helper
        self.config = config
        self.logger = global_logger.get_logger()
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable] = None
        
        # 获取配置
        accessibility_config = config.get('accessibility_monitor', {})
        self.package_name = accessibility_config.get('package_name', 'com.wangba.wbclient')
        self.packet_keywords = accessibility_config.get('packet_keywords', ['红包', '领取'])
        self.button_keywords = accessibility_config.get('button_keywords', ['开', '打开', '领取红包'])
        self.check_interval = accessibility_config.get('check_interval', 1.0)
        self.fallback_to_scan = accessibility_config.get('fallback_to_scan', True)
        self._min_event_interval = accessibility_config.get('min_event_interval', 0.1)
        
        # uiautomator2 设备实例
        self._device = None
        self._watchers = {}
        
        # 事件去重
        self._last_event_time = 0.0
        self._event_lock = threading.Lock()
        
        # 错误处理和降级
        self._consecutive_failures = 0
        self._max_consecutive_failures = 5
        self._error_callback: Optional[Callable] = None
        self._fatal_error = False
        
        # 统计信息
        self._total_events = 0
        self._packet_events = 0
        self._button_events = 0
        self._failed_events = 0
        self._latencies: List[float] = []
        self._start_time = 0.0
        
        # 性能监控
        self._max_latency = 0.0
        self._min_latency = float('inf')
        self._total_latency = 0.0
        
    def start(self, callback: Callable) -> bool:
        """
        启动无障碍事件监听
        
        Args:
            callback: 红包事件回调函数，接收event_info参数
            
        Returns:
            是否成功启动
        """
        if self._running:
            self.logger.warning("无障碍事件监听器已在运行")
            return False
        
        # 检查无障碍权限
        if not self._check_accessibility_permission():
            self.logger.error("无障碍服务权限未授予，无法启动监听器")
            # 触发降级回调
            if self._error_callback:
                self._error_callback('no_permission', '无障碍服务权限未授予')
            return False
        
        self._callback = callback
        self._running = True
        self._start_time = time.time()
        
        # 创建监听线程
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()
        
        self.logger.info("无障碍事件监听器已启动")
        return True
    
    def stop(self) -> None:
        """停止无障碍事件监听"""
        if not self._running:
            return
        
        self._running = False
        
        # 移除所有 watcher
        if self._device:
            for watcher_name in self._watchers:
                self._device.watcher.remove(watcher_name)
            self._watchers.clear()
        
        # 等待线程结束
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        
        # 输出统计信息
        self._log_statistics()
        
        self.logger.info("无障碍事件监听器已停止")
    
    def _check_accessibility_permission(self) -> bool:
        """
        检查无障碍服务权限
        
        Returns:
            是否已授予权限
        """
        try:
            device = self.adb_helper._device
            if not device:
                self.logger.error("无法获取设备实例")
                return False
            
            # 检查无障碍服务是否可用
            info = device.info
            if not info:
                self.logger.error("无法获取设备信息，请检查设备连接")
                return False
            
            # 尝试获取当前应用信息
            current_app = device.app_current()
            if not current_app:
                self.logger.warning("无法获取当前应用信息，无障碍服务可能未启用")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"检查无障碍权限失败: {e}")
            return False
    
    def _watch_loop(self) -> None:
        """监听循环"""
        self.logger.info("无障碍事件监听循环已开始")
        
        try:
            # 获取 uiautomator2 设备实例
            self._device = self.adb_helper._device
            
            # 创建红包元素监听器
            self._setup_packet_watcher()
            
            # 创建开按钮监听器
            self._setup_button_watcher()
            
            # 启动所有 watcher
            self._device.watcher.start(1.0)  # 1秒检查间隔
            
            self.logger.info(f"已启动 {len(self._watchers)} 个 watcher 监听器")
            
            # 主循环：维护心跳和统计
            while self._running:
                time.sleep(5.0)
                
                # 定期输出性能统计
                if self._total_events > 0 and self._total_events % 10 == 0:
                    self._log_statistics()
                    
        except Exception as e:
            self.logger.error(f"监听循环发生错误: {e}，监听器将停止运行")
            self._consecutive_failures += 1
            
            # 触发降级回调
            if self._consecutive_failures >= self._max_consecutive_failures:
                self.logger.error(f"连续失败次数达到上限 ({self._max_consecutive_failures})，触发降级")
                self._fatal_error = True
                if self._error_callback:
                    self._error_callback('watcher_error', f'监听循环错误: {e}')
        finally:
            # 清理 watcher
            if self._device:
                try:
                    self._device.watcher.stop()
                except Exception as e:
                    self.logger.error(f"停止 watcher 时发生错误: {e}")
    
    def _setup_packet_watcher(self) -> None:
        """设置红包元素监听器"""
        def packet_handler(event):
            """
            红包元素事件处理器
            
            Args:
                event: UI元素事件
            """
            start_time = time.time()
            
            try:
                # 获取元素信息
                element = event.selector
                if not element:
                    return
                
                # 获取元素位置
                bounds = element.info.get('bounds', {})
                x = bounds.get('left', 0) + (bounds.get('right', 0) - bounds.get('left', 0)) // 2
                y = bounds.get('top', 0) + (bounds.get('bottom', 0) - bounds.get('top', 0)) // 2
                
                # 获取元素文本
                text = element.info.get('text', '')
                content_desc = element.info.get('contentDescription', '')
                
                # 计算延迟
                latency = (time.time() - start_time) * 1000  # 毫秒
                
                with self._event_lock:
                    self._total_events += 1
                    self._packet_events += 1
                    
                    # 更新延迟统计
                    self._update_latency_stats(latency)
                
                # 触发回调
                self._trigger_callback({
                    'event_type': 'packet',
                    'text': text,
                    'content_description': content_desc,
                    'position': (x, y),
                    'bounds': bounds,
                    'latency': latency,
                    'timestamp': time.time()
                })
                
                self.logger.debug(f"捕获红包元素事件: 文本='{text}', 位置=({x}, {y}), 延迟={latency:.2f}ms")
                
            except Exception as e:
                self.logger.error(f"红包元素事件处理失败: {e}")
                with self._event_lock:
                    self._failed_events += 1
                    self._consecutive_failures += 1
        
        # 为每个关键词创建 watcher
        for keyword in self.packet_keywords:
            watcher_name = f'packet_{keyword}'
            pattern = f'{keyword}'
            
            # 注册 watcher
            self._device.watcher.when(pattern).call(packet_handler)
            self._watchers[watcher_name] = pattern
            
            self.logger.info(f"已注册红包监听器: {watcher_name} (匹配: {pattern})")
    
    def _setup_button_watcher(self) -> None:
        """设置开按钮监听器"""
        def button_handler(event):
            """
            开按钮事件处理器（优先级高于红包元素）
            
            Args:
                event: UI元素事件
            """
            start_time = time.time()
            
            try:
                # 获取元素信息
                element = event.selector
                if not element:
                    return
                
                # 获取元素位置
                bounds = element.info.get('bounds', {})
                x = bounds.get('left', 0) + (bounds.get('right', 0) - bounds.get('left', 0)) // 2
                y = bounds.get('top', 0) + (bounds.get('bottom', 0) - bounds.get('top', 0)) // 2
                
                # 获取元素文本
                text = element.info.get('text', '')
                content_desc = element.info.get('contentDescription', '')
                
                # 计算延迟
                latency = (time.time() - start_time) * 1000  # 毫秒
                
                with self._event_lock:
                    self._total_events += 1
                    self._button_events += 1
                    
                    # 更新延迟统计
                    self._update_latency_stats(latency)
                
                # 触发回调（优先级高）
                self._trigger_callback({
                    'event_type': 'button',
                    'priority': 'high',
                    'text': text,
                    'content_description': content_desc,
                    'position': (x, y),
                    'bounds': bounds,
                    'latency': latency,
                    'timestamp': time.time()
                })
                
                self.logger.debug(f"捕获开按钮事件: 文本='{text}', 位置=({x}, {y}), 延迟={latency:.2f}ms")
                
            except Exception as e:
                self.logger.error(f"开按钮事件处理失败: {e}")
                with self._event_lock:
                    self._failed_events += 1
                    self._consecutive_failures += 1

        
        # 为每个关键词创建 watcher
        for keyword in self.button_keywords:
            watcher_name = f'button_{keyword}'
            pattern = f'{keyword}'
            
            # 注册 watcher
            self._device.watcher.when(pattern).call(button_handler)
            self._watchers[watcher_name] = pattern
            
            self.logger.info(f"已注册开按钮监听器: {watcher_name} (匹配: {pattern})")
    
    def _trigger_callback(self, event_info: Dict[str, Any]) -> None:
        """
        触发回调函数（带去重和最小间隔控制）
        
        Args:
            event_info: 事件信息
        """
        current_time = time.time()
        
        # 检查最小事件间隔
        with self._event_lock:
            if current_time - self._last_event_time < self._min_event_interval:
                self.logger.debug(f"事件过于频繁，跳过处理")
                return
            
            self._last_event_time = current_time
        
        # 触发回调
        if self._callback:
            try:
                self._callback(event_info)
            except Exception as e:
                self.logger.error(f"回调函数执行失败: {e}")
    
    def _update_latency_stats(self, latency: float) -> None:
        """
        更新延迟统计信息
        
        Args:
            latency: 延迟时间（毫秒）
        """
        self._latencies.append(latency)
        
        # 更新最大/最小延迟
        if latency > self._max_latency:
            self._max_latency = latency
        if latency < self._min_latency:
            self._min_latency = latency
        
        # 更新总延迟（用于计算平均值）
        self._total_latency += latency
        
        # 限制延迟列表大小
        if len(self._latencies) > 1000:
            self._latencies = self._latencies[-500:]
    
    def _log_statistics(self) -> None:
        """输出性能统计信息"""
        if self._total_events == 0:
            return
        
        avg_latency = self._total_latency / self._total_events
        
        elapsed = time.time() - self._start_time
        event_rate = self._total_events / elapsed if elapsed > 0 else 0
        
        self.logger.info(
            f"无障碍监听统计: "
            f"总事件={self._total_events}, "
            f"红包事件={self._packet_events}, "
            f"按钮事件={self._button_events}, "
            f"失败事件={self._failed_events}, "
            f"平均延迟={avg_latency:.2f}ms, "
            f"最大延迟={self._max_latency:.2f}ms, "
            f"最小延迟={self._min_latency:.2f}ms, "
            f"事件率={event_rate:.2f}事件/秒, "
            f"运行时间={elapsed:.1f}秒"
        )
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        if self._total_events == 0:
            return {}
        
        avg_latency = self._total_latency / self._total_events
        
        return {
            'total_events': self._total_events,
            'packet_events': self._packet_events,
            'button_events': self._button_events,
            'failed_events': self._failed_events,
            'average_latency_ms': avg_latency,
            'max_latency_ms': self._max_latency,
            'min_latency_ms': self._min_latency if self._min_latency != float('inf') else 0,
            'uptime_seconds': time.time() - self._start_time
        }
    
    def is_running(self) -> bool:
        """
        检查是否正在运行
        
        Returns:
            是否正在运行
        """
        return self._running
    
    def check_health(self) -> bool:
        """
        检查监听器健康状态
        
        Returns:
            是否健康
        """
        if not self._running:
            return False
        
        if not self._device:
            return False
        
        # 检查是否存在致命错误
        if self._fatal_error:
            self.logger.error("检测到致命错误，建议切换到备用方案")
            return False
        
        # 检查连续失败次数
        if self._consecutive_failures >= self._max_consecutive_failures:
            self.logger.error(f"连续失败次数过多 ({self._consecutive_failures}/{self._max_consecutive_failures})，建议切换到备用方案")
            return False
        
        # 检查最近是否有事件
        if self._total_events > 0:
            time_since_last_event = time.time() - self._last_event_time
            # 如果30秒内没有事件，可能存在问题
            if time_since_last_event > 30.0:
                self.logger.warning(f"长时间未检测到事件（{time_since_last_event:.1f}秒）")
                return False
        
        return True
    
    def set_error_callback(self, callback: Callable) -> None:
        """
        设置错误回调函数（用于降级机制）
        
        Args:
            callback: 错误回调函数，接收 (error_type, error_message) 参数
        """
        self._error_callback = callback
        self.logger.info("已设置错误回调函数")
    
    def get_consecutive_failures(self) -> int:
        """
        获取连续失败次数
        
        Returns:
            连续失败次数
        """
        return self._consecutive_failures
    
    def has_fatal_error(self) -> bool:
        """
        检查是否存在致命错误
        
        Returns:
            是否存在致命错误
        """
        return self._fatal_error
    
    def reset_failure_count(self) -> None:
        """重置失败计数"""
        self._consecutive_failures = 0
        self._fatal_error = False
        self.logger.info("已重置失败计数")