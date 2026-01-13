"""
Updated AccessibilityWatcher using d.watch() method
This version uses d.watch() which is more reliable
"""
import time
import threading
from typing import Callable, Optional, Dict, Any, List
from ..utils.adb_helper import ADBHelper
from ..utils.logger import global_logger


class AccessibilityWatcher:
    """无障碍事件监听器 - d.watch()版本"""
    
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
        self.package_name = accessibility_config.get('package_name', 'com.wodi.who')
        self.packet_keywords = accessibility_config.get('packet_keywords', ['红包', '领取'])
        self.button_keywords = accessibility_config.get('button_keywords', ['开', '打开'])
        
        # uiautomator2 设备实例
        self._device = None
        
        # 事件统计
        self._total_events = 0
        self._packet_events = 0
        self._button_events = 0
        self._failed_events = 0
        self._start_time = 0.0
        
        # 性能监控
        self._max_latency = 0.0
        self._min_latency = float('inf')
        self._total_latency = 0.0
        self._latencies: List[float] = []
        
        # 最后事件时间（用于去重）
        self._last_event_time = 0.0
        self._event_lock = threading.Lock()
        self._min_event_interval = 0.1
    
    def start(self, callback: Callable) -> bool:
        """
        启动无障碍事件监听（使用d.watch()方法）
        
        Args:
            callback: 红包事件回调函数，接收event_info参数
             
        Returns:
            是否成功启动
        """
        if self._running:
            self.logger.warning("无障碍事件监听器已在运行")
            return False
        
        self.logger.info("启动无障碍事件监听器（d.watch()版本）")
        
        try:
            # 获取 uiautomator2 设备实例
            self._device = self.adb_helper._device
            if not self._device:
                self.logger.error("无法获取设备实例")
                return False
            
            # 设置回调
            self._callback = callback
            self._running = True
            self._start_time = time.time()
            
            # 创建监听线程
            self._thread = threading.Thread(target=self._watch_loop, daemon=True)
            self._thread.start()
            
            self.logger.info("无障碍事件监听器已启动（d.watch()方法）")
            return True
            
        except Exception as e:
            self.logger.error(f"启动无障碍监听器失败: {e}")
            return False
    
    def stop(self) -> None:
        """停止无障碍事件监听"""
        if not self._running:
            return
        
        self._running = False
        
        # 停止d.watch
        if self._device:
            try:
                self._device.watch.stop()
                self.logger.info("d.watch()已停止")
            except Exception as e:
                self.logger.error(f"停止d.watch()时发生错误: {e}")
        
        # 等待线程结束
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
    
    def _watch_loop(self) -> None:
        """监听循环（使用d.watch()方法）"""
        self.logger.info("d.watch()监听循环已开始")
        
        packet_keywords = set(self.packet_keywords)
        button_keywords = set(self.button_keywords)
        
        try:
            # 监听所有可访问性节点变化
            def on_node_change(node):
                """节点变化处理器"""
                try:
                    if not hasattr(node, 'info'):
                        return
                    
                    info = node.info
                    package = info.get('packageName', '')
                    
                    # 只处理玩吧APP的节点
                    if 'wodi' not in package and 'wangba' not in package:
                        return
                    
                    text = info.get('text', '')
                    content_desc = info.get('contentDescription', '')
                    bounds = info.get('bounds', {})
                    
                    # 检查是否为红包
                    is_packet = any(kw in text or kw in content_desc 
                                     for kw in packet_keywords)
                    
                    # 检查是否为按钮
                    is_button = any(kw in text or kw in content_desc 
                                     for kw in button_keywords)
                    
                    if not (is_packet or is_button):
                        return
                    
                    # 计算延迟
                    latency = (time.time() - self._start_time) * 1000
                    with self._event_lock:
                        self._total_events += 1
                        
                        if is_packet:
                            self._packet_events += 1
                        else:
                            self._button_events += 1
                        
                        # 更新延迟统计
                        self._update_latency_stats(latency)
                    
                    # 触发回调
                    if self.callback:
                        self.callback({
                            'event_type': 'packet' if is_packet else 'button',
                            'text': text,
                            'content_description': content_desc,
                            'position': self._get_position(bounds),
                            'bounds': bounds,
                            'latency': latency,
                            'timestamp': time.time()
                        })
                    
                except Exception as e:
                    self.logger.error(f"处理节点变化时发生错误: {e}")
            
            # 启动监听
            self.device.watch.on(change=on_node_change)
            self.device.watch.start(1.0)  # 1秒检查间隔
            
            self.logger.info("d.watch()监听器已启动，检查间隔: 1秒")
            
            # 主循环：维护心跳和统计
            while self._running:
                time.sleep(5.0)
                
                # 每10秒输出一次性能统计
                if self._total_events > 0 and self._total_events % 10 == 0:
                    self._log_statistics()
            
        except Exception as e:
            self.logger.error(f"监听循环发生错误: {e}")
            self._running = False
            if self.callback:
                self.callback({
                    'event_type': 'error',
                    'text': f'监听循环错误: {str(e)}',
                    'error': e
                })
    
    def _get_position(self, bounds: Dict) -> Optional[Tuple[int, int]]:
        """从bounds获取中心位置"""
        try:
            left = bounds.get('left', 0)
            right = bounds.get('right', left)
            top = bounds.get('top', 0)
            bottom = bounds.get('bottom', top)
            
            x = left + (right - left) // 2
            y = top + (bottom - top) // 2
            
            return (x, y)
        except Exception as e:
            return None
    
    def _update_latency_stats(self, latency: float) -> None:
        """更新延迟统计"""
        self._latencies.append(latency)
        
        if latency > self._max_latency:
            self._max_latency = latency
        
        if latency < self._min_latency:
            self._min_latency = latency
        
        self._total_latency += latency
        
        # 限制列表大小
        if len(self._latencies) > 500:
            self._latencies = self._latencies[-500:]
    
    def _log_statistics(self) -> None:
        """输出性能统计"""
        if self._total_events == 0:
            return
        
        avg_latency = self._total_latency / self._total_events
        
        elapsed = time.time() - self._start_time
        event_rate = self._total_events / elapsed if elapsed > 0 else 0
        
        self.logger.info(
            f"无障碍监听统计: "
            f"总事件数={self._total_events}, "
            f"红包事件={self._packet_events}, "
            f"按钮事件={self.button_events}, "
            f"平均延迟={avg_latency:.2f}ms, "
            f"事件率={event_rate:.2f}事件/秒, "
            f"运行时间={elapsed:.1f}秒"
        )
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        return {
            'total_events': self._total_events,
            'packet_events': self._packet_events,
            'button_events': self._button_events,
            'average_latency': self._total_latency / self._total_events if self._total_events > 0 else 0,
            'max_latency': self._max_latency if self._max_latency > 0 else 0,
            'min_latency': self._min_latency if self._min_latency != float('inf') else 0,
            'uptime_seconds': time.time() - self._start_time if self._start_time > 0 else 0,
            'event_rate': self._total_events / (time.time() - self._start_time) if self._start_time > 0 else 0
        }
    
    def is_running(self) -> bool:
        """
        检查是否正在运行
        
        Returns:
            是否正在运行
        """
        return self._running
