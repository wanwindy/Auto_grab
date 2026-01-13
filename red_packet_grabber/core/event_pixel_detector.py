"""
事件像素检测器模块
事件驱动 + 快速像素分析的混合引擎

工作流程：
1. 监控顶部聊天区域变化（2-3ms）
2. 检测到新消息 → 点击聊天框入口（3ms）
3. 快速像素检测红包位置（15-25ms）
4. 点击"开"按钮（3ms）

总延迟：23-34ms（不含界面加载150ms）
"""

import time
import threading
from typing import Callable, Optional, Dict, Any
from ..utils.adb_helper import ADBHelper
from ..utils.chat_area_monitor import ChatAreaMonitor
from ..utils.fast_pixel_detector import FastPixelDetector
from ..utils.logger import global_logger


class EventPixelDetector:
    """事件驱动 + 快速像素检测混合引擎"""
    
    def __init__(self, adb_helper: ADBHelper, config: Dict[str, Any]):
        """
        初始化事件像素检测器
        
        Args:
            adb_helper: ADB辅助工具实例
            config: 配置字典
        """
        self.adb_helper = adb_helper
        self.config = config
        self.logger = global_logger.get_logger()
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable] = None
        
        # 获取配置
        detector_config = config.get('event_pixel_detector', {})
        
        # 初始化子模块
        self.chat_monitor = ChatAreaMonitor(config)
        self.pixel_detector = FastPixelDetector(config)
        
        # 聊天框入口坐标
        chat_entrance = detector_config.get('chat_entrance', {})
        self.chat_entrance_pos = (
            chat_entrance.get('x', 42),
            chat_entrance.get('y', 573)
        )
        
        # 性能配置
        self.auto_return = detector_config.get('auto_return', True)
        self.interface_load_delay = detector_config.get('interface_load_delay', 0.15)
        
        # 统计信息
        self._total_detections = 0
        self._successful_grabs = 0
        self._failed_grabs = 0
        self._latencies = []
        self._start_time = 0.0
        
        self.logger.info("事件像素检测器初始化完成")
    
    def start(self, callback: Optional[Callable] = None) -> bool:
        """
        启动检测器
        
        Args:
            callback: 可选的红包事件回调函数
            
        Returns:
            是否成功启动
        """
        if self._running:
            self.logger.warning("事件像素检测器已在运行")
            return False
        
        self._callback = callback
        self._running = True
        self._start_time = time.time()
        
        # 创建检测线程
        self._thread = threading.Thread(target=self._detection_loop, daemon=True)
        self._thread.start()
        
        self.logger.info("事件像素检测器已启动")
        return True
    
    def stop(self) -> None:
        """停止检测器"""
        if not self._running:
            return
        
        self._running = False
        
        # 等待线程结束
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        
        # 输出统计信息
        self._log_statistics()
        
        self.logger.info("事件像素检测器已停止")
    
    def _detection_loop(self) -> None:
        """检测循环（主工作线程）"""
        self.logger.info("事件像素检测循环已开始")
        
        while self._running:
            try:
                # 检查设备连接
                if not self.adb_helper.is_connected():
                    self.logger.warning("设备未连接，等待重新连接...")
                    time.sleep(2.0)
                    continue
                
                # 获取屏幕截图
                screenshot = self.adb_helper.screenshot_cv()
                
                if screenshot is None:
                    self.logger.error("获取屏幕截图失败")
                    time.sleep(0.1)
                    continue
                
                # 1. 事件监控：检测聊天区域红包消息（2-3ms）
                if self.chat_monitor.has_new_red_packet_message(screenshot):
                    self._total_detections += 1
                    
                    # 2. 执行抢红包流程
                    self._execute_grab_flow()
                    
                    # 短暂休息，避免重复触发
                    time.sleep(0.5)
                else:
                    # 没有新消息，短暂休息后继续监控
                    time.sleep(0.01)  # 10ms检查间隔
                    
            except Exception as e:
                self.logger.error(f"检测循环发生错误: {e}")
                time.sleep(1.0)
    
    def _execute_grab_flow(self) -> None:
        """
        执行抢红包流程
        
        流程：
        1. 点击聊天框入口（3ms）
        2. 等待界面加载（150ms）
        3. 快速像素检测红包位置（15-25ms）
        4. 点击"开"按钮（3ms）
        5. 返回游戏界面（可选）
        """
        start_time = time.time()
        
        try:
            self.logger.info("开始抢红包流程...")
            
            # Step 1: 点击聊天框入口（3ms）
            self.logger.debug(f"点击聊天框入口: {self.chat_entrance_pos}")
            self.adb_helper.tap(
                self.chat_entrance_pos[0], 
                self.chat_entrance_pos[1], 
                fast=True
            )
            
            # Step 2: 等待聊天界面加载（150ms，APP自身延迟）
            time.sleep(self.interface_load_delay)
            
            # Step 3: 获取聊天界面截图并检测红包
            chat_screenshot = self.adb_helper.screenshot_cv()
            
            if chat_screenshot is None:
                self.logger.error("获取聊天界面截图失败")
                self._failed_grabs += 1
                return
            
            # 快速像素检测红包"开"按钮位置（15-25ms）
            packet_pos = self.pixel_detector.locate_red_packet(chat_screenshot)
            
            if packet_pos:
                # Step 4: 点击"开"按钮（3ms）
                self.logger.info(f"点击红包按钮: {packet_pos}")
                self.adb_helper.tap(packet_pos[0], packet_pos[1], fast=True)
                
                self._successful_grabs += 1
                
                # 等待红包打开
                time.sleep(0.1)
            else:
                self.logger.warning("未检测到红包，可能已被抢完")
                self._failed_grabs += 1
            
            # Step 5: 返回游戏界面（可选）
            if self.auto_return:
                self.logger.debug("返回游戏界面")
                time.sleep(0.3)  # 等待红包结果显示
                self.adb_helper.keyevent(4)  # 按返回键
            
            # 记录延迟
            latency = (time.time() - start_time) * 1000
            self._latencies.append(latency)
            
            self.logger.info(f"抢红包流程完成，总耗时: {latency:.2f}ms")
            
            # 触发回调
            if self._callback:
                self._callback({
                    'event_type': 'pixel_detection',
                    'success': packet_pos is not None,
                    'position': packet_pos,
                    'latency': latency,
                    'timestamp': time.time()
                })
                
        except Exception as e:
            self.logger.error(f"抢红包流程失败: {e}")
            self._failed_grabs += 1
    
    def _log_statistics(self) -> None:
        """输出统计信息"""
        if self._total_detections == 0:
            return
        
        elapsed = time.time() - self._start_time
        success_rate = self._successful_grabs / self._total_detections
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0
        
        self.logger.info(
            f"事件像素检测统计: "
            f"总检测={self._total_detections}, "
            f"成功={self._successful_grabs}, "
            f"失败={self._failed_grabs}, "
            f"成功率={success_rate:.1%}, "
            f"平均延迟={avg_latency:.2f}ms, "
            f"运行时间={elapsed:.1f}秒"
        )
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        elapsed = time.time() - self._start_time if self._start_time > 0 else 0
        success_rate = self._successful_grabs / self._total_detections if self._total_detections > 0 else 0
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0
        
        return {
            'total_detections': self._total_detections,
            'successful_grabs': self._successful_grabs,
            'failed_grabs': self._failed_grabs,
            'success_rate': success_rate,
            'average_latency_ms': avg_latency,
            'uptime_seconds': elapsed,
            'chat_monitor': self.chat_monitor.get_statistics(),
            'pixel_detector': self.pixel_detector.get_statistics()
        }
    
    def is_running(self) -> bool:
        """
        检查是否正在运行
        
        Returns:
            是否正在运行
        """
        return self._running
