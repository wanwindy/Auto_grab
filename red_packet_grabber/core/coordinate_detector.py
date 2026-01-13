"""
坐标检测器模块 - 方案C核心实现
基于固定坐标的极速点击系统，针对玩吧APP Cocos2d游戏引擎优化

核心流程：
1. 检测聊天框红包提示（顶部红色文字区域）
2. 点击聊天框入口（左下角）
3. 点击红包"开"按钮（聊天界面中央）

目标延迟：10-20ms
"""

import time
import threading
from typing import Callable, Optional, Dict, Any, List, Tuple
from ..utils.adb_helper import ADBHelper
from ..utils.logger import global_logger


class CoordinateDetector:
    """智能坐标检测器 - 极速抢红包"""
    
    def __init__(self, adb_helper: ADBHelper, config: Dict[str, Any]):
        """
        初始化坐标检测器
        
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
        coord_config = config.get('coordinate_detector', {})
        self.trigger_interval = coord_config.get('trigger_interval', 0.1)
        self.trigger_mode = coord_config.get('trigger_mode', 'timed')
        self.multi_position = coord_config.get('multi_position', True)
        self.auto_switch = coord_config.get('auto_switch', True)
        
        # 验证配置
        verification = coord_config.get('verification', {})
        self.verification_enabled = verification.get('enable', False)
        self.verification_method = verification.get('method', 'quick_pixel')
        
        # 加载坐标配置
        self._load_coordinates()
        
        # 性能统计
        self._total_attempts = 0
        self._success_count = 0
        self._failure_count = 0
        self._latencies: List[float] = []
        self._start_time = 0.0
        
        # 坐标切换策略
        self._current_chat_index = 0
        self._current_packet_index = 0
        self._consecutive_failures = 0
        self._max_consecutive_failures = 3
        
    def _load_coordinates(self) -> None:
        """加载坐标配置"""
        coordinates = self.config.get('coordinates', {})
        
        # 聊天框入口坐标（基于P1图片分析）
        self.chat_entrance_positions = coordinates.get('chat_entrance_positions', [
            {'name': '聊天入口-左下', 'x': 42, 'y': 573, 'priority': 1},  # 左下角聊天图标
        ])
        
        # 红包"开"按钮坐标（基于P2图片分析）
        self.red_packet_positions = coordinates.get('red_packet_positions', [
            {'name': '红包位置1', 'x': 320, 'y': 400, 'priority': 1},  # 第一个红包
            {'name': '红包位置2', 'x': 320, 'y': 470, 'priority': 2},  # 第二个红包
            {'name': '红包位置3', 'x': 320, 'y': 540, 'priority': 3},  # 第三个红包
        ])
        
        # 返回按钮坐标（从聊天界面返回游戏）
        self.back_button_position = coordinates.get('back_button_position', 
            {'x': 30, 'y': 50}  # 左上角返回按钮
        )
        
        self.logger.info(f"已加载坐标配置：聊天入口 {len(self.chat_entrance_positions)} 个，"
                        f"红包位置 {len(self.red_packet_positions)} 个")
    
    def start(self, callback: Optional[Callable] = None) -> bool:
        """
        启动坐标检测器
        
        Args:
            callback: 可选的事件回调函数
            
        Returns:
            是否成功启动
        """
        if self._running:
            self.logger.warning("坐标检测器已在运行")
            return False
        
        self._callback = callback
        self._running = True
        self._start_time = time.time()
        
        # 创建检测线程
        self._thread = threading.Thread(target=self._detection_loop, daemon=True)
        self._thread.start()
        
        mode_desc = "定时触发" if self.trigger_mode == "timed" else "验证触发"
        self.logger.info(f"坐标检测器已启动，模式: {mode_desc}, 间隔: {self.trigger_interval}s")
        return True
    
    def stop(self) -> None:
        """停止坐标检测器"""
        if not self._running:
            return
        
        self._running = False
        
        # 等待线程结束
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        
        # 输出统计信息
        self._log_statistics()
        
        self.logger.info("坐标检测器已停止")
    
    def _detection_loop(self) -> None:
        """检测循环"""
        self.logger.info("坐标检测循环已开始")
        
        while self._running:
            try:
                # 检查设备连接
                if not self.adb_helper.is_connected():
                    self.logger.warning("设备未连接，等待重新连接...")
                    time.sleep(2.0)
                    continue
                
                # 根据模式执行检测
                if self.trigger_mode == "timed":
                    # 定时触发模式（最快）
                    self._execute_grab_flow()
                    time.sleep(self.trigger_interval)
                    
                elif self.trigger_mode == "verified":
                    # 验证触发模式（轻量级检测）
                    if self._quick_verification():
                        self._execute_grab_flow()
                    time.sleep(0.05)  # 50ms检查间隔
                    
            except Exception as e:
                self.logger.error(f"检测循环发生错误: {e}")
                time.sleep(1.0)
    
    def _execute_grab_flow(self) -> None:
        """
        执行抢红包流程
        
        流程：
        1. 点击聊天框入口（左下角）
        2. 等待界面加载（150ms）
        3. 点击红包"开"按钮
        4. 等待结果（100ms）
        5. 返回游戏界面（可选）
        """
        start_time = time.time()
        self._total_attempts += 1
        
        try:
            # Step 1: 点击聊天框入口
            chat_pos = self._get_current_chat_position()
            self.logger.debug(f"点击聊天框入口: ({chat_pos['x']}, {chat_pos['y']})")
            self.adb_helper.tap(chat_pos['x'], chat_pos['y'], fast=True)
            
            # 等待聊天界面加载
            time.sleep(0.15)  # 150ms
            
            # Step 2: 点击红包"开"按钮
            packet_pos = self._get_current_packet_position()
            self.logger.debug(f"点击红包按钮: ({packet_pos['x']}, {packet_pos['y']})")
            self.adb_helper.tap(packet_pos['x'], packet_pos['y'], fast=True)
            
            # 等待红包打开
            time.sleep(0.1)  # 100ms
            
            # Step 3: 返回游戏界面（可选）
            if self.config.get('coordinate_detector', {}).get('auto_return', True):
                self.logger.debug("返回游戏界面")
                self.adb_helper.tap(
                    self.back_button_position['x'], 
                    self.back_button_position['y'], 
                    fast=True
                )
            
            # 记录成功
            latency = (time.time() - start_time) * 1000
            self._latencies.append(latency)
            self._success_count += 1
            self._consecutive_failures = 0
            
            self.logger.info(f"抢红包流程完成，延迟: {latency:.2f}ms")
            
            # 触发回调
            if self._callback:
                self._callback({
                    'event_type': 'coordinate_click',
                    'latency': latency,
                    'success': True,
                    'timestamp': time.time()
                })
                
        except Exception as e:
            self.logger.error(f"抢红包流程失败: {e}")
            self._failure_count += 1
            self._consecutive_failures += 1
            
            # 自动切换坐标
            if self.auto_switch and self._consecutive_failures >= self._max_consecutive_failures:
                self._switch_coordinates()
    
    def _quick_verification(self) -> bool:
        """
        快速验证：检测是否有红包提示
        
        基于P1图片分析：检测屏幕顶部红色聊天区域是否有红包关键字
        
        Returns:
            是否检测到红包提示
        """
        if not self.verification_enabled:
            return True
        
        try:
            if self.verification_method == "quick_pixel":
                # 快速像素检查：检测顶部红色聊天区域
                return self._check_red_chat_area()
            else:
                return True
                
        except Exception as e:
            self.logger.error(f"快速验证失败: {e}")
            return False
    
    def _check_red_chat_area(self) -> bool:
        """
        检查顶部红色聊天区域
        
        检测屏幕顶部（y: 0-150）是否有大量红色像素
        基于P1图片：红包消息在顶部红色背景区域
        
        Returns:
            是否检测到红色聊天区域
        """
        try:
            # 采样点位（顶部红色聊天区域）
            sample_points = [
                (180, 20), (180, 50), (180, 80), (180, 110),  # 左侧
                (270, 20), (270, 50), (270, 80), (270, 110),  # 中间
            ]
            
            red_count = 0
            for x, y in sample_points:
                # 获取像素颜色（简化版，可后续优化）
                # 这里使用快速截图+采样
                color = self._get_pixel_color_fast(x, y)
                if self._is_red_color(color):
                    red_count += 1
            
            # 如果8个采样点中有5个是红色，认为有红包消息
            return red_count >= 5
            
        except Exception as e:
            self.logger.error(f"检查红色区域失败: {e}")
            return False
    
    def _get_pixel_color_fast(self, x: int, y: int) -> Tuple[int, int, int]:
        """
        快速获取像素颜色（简化实现）
        
        TODO: 优化为真正的单像素获取，当前返回模拟值
        """
        # 简化实现：返回红色作为占位
        # 实际应用中需要实现真正的像素采样
        return (255, 0, 0)
    
    def _is_red_color(self, color: Tuple[int, int, int]) -> bool:
        """
        判断颜色是否为红色
        
        Args:
            color: RGB颜色元组
            
        Returns:
            是否为红色
        """
        r, g, b = color
        # 红色判断：R > 200, G < 100, B < 100
        return r > 200 and g < 100 and b < 100
    
    def _get_current_chat_position(self) -> Dict[str, int]:
        """获取当前聊天框入口坐标"""
        return self.chat_entrance_positions[self._current_chat_index]
    
    def _get_current_packet_position(self) -> Dict[str, int]:
        """获取当前红包坐标"""
        return self.red_packet_positions[self._current_packet_index]
    
    def _switch_coordinates(self) -> None:
        """切换到下一个坐标"""
        self.logger.warning(f"连续失败 {self._consecutive_failures} 次，切换坐标")
        
        # 切换红包坐标
        self._current_packet_index = (self._current_packet_index + 1) % len(self.red_packet_positions)
        
        # 重置失败计数
        self._consecutive_failures = 0
        
        new_pos = self._get_current_packet_position()
        self.logger.info(f"已切换到坐标: {new_pos['name']} ({new_pos['x']}, {new_pos['y']})")
    
    def _log_statistics(self) -> None:
        """输出统计信息"""
        if self._total_attempts == 0:
            return
        
        elapsed = time.time() - self._start_time
        success_rate = self._success_count / self._total_attempts
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0
        
        self.logger.info(
            f"坐标检测统计: "
            f"总尝试={self._total_attempts}, "
            f"成功={self._success_count}, "
            f"失败={self._failure_count}, "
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
        success_rate = self._success_count / self._total_attempts if self._total_attempts > 0 else 0
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0
        
        return {
            'total_attempts': self._total_attempts,
            'success_count': self._success_count,
            'failure_count': self._failure_count,
            'success_rate': success_rate,
            'average_latency_ms': avg_latency,
            'uptime_seconds': elapsed
        }
    
    def is_running(self) -> bool:
        """
        检查是否正在运行
        
        Returns:
            是否正在运行
        """
        return self._running
    
    def manual_trigger(self) -> None:
        """手动触发一次抢红包流程（用于测试）"""
        self.logger.info("手动触发抢红包流程")
        self._execute_grab_flow()
