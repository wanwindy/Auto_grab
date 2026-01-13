"""
自动化操作模块
实现抢红包流程（打开红包界面、识别并点击"开"按钮、处理结果）
"""

import time
import threading
from typing import Optional, Dict, Any, Tuple
from ..utils.adb_helper import ADBHelper
from ..utils.image_matcher import ImageMatcher
from ..utils.performance import Timer
from ..utils.logger import global_logger


class Automation:
    """自动化操作器"""
    
    def __init__(
        self,
        adb_helper: ADBHelper,
        image_matcher: ImageMatcher,
        config: Dict[str, Any]
    ):
        """
        初始化自动化操作器
        
        Args:
            adb_helper: ADB辅助工具实例
            image_matcher: 图像匹配器实例
            config: 配置字典
        """
        self.adb_helper = adb_helper
        self.image_matcher = image_matcher
        self.config = config
        self.logger = global_logger.get_logger()
        
        # 性能配置
        self.use_fast_click = config.get('performance', {}).get('use_fast_click', True)
        self.operation_timeout = config.get('performance', {}).get('operation_timeout', 5)
        
        # 坐标配置
        self.coordinates_config = config.get('coordinates', {})
        self.click_offset = self.coordinates_config.get('click_offset', {'x': 0, 'y': 0})
        
        # 状态标志
        self._processing = False
        self._lock = threading.Lock()
        
        # 统计信息
        self._total_attempts = 0
        self._success_count = 0
        self._failure_count = 0
        self._timeout_count = 0
    
    def grab_red_packet(self, event_info: Dict[str, Any]) -> bool:
        """
        执行抢红包流程
        
        Args:
            event_info: 事件信息
            
        Returns:
            是否成功完成抢红包
        """
        # 检查是否已经有任务在处理
        with self._lock:
            if self._processing:
                self.logger.debug("已有抢红包任务在处理，跳过此事件")
                return False
            
            self._processing = True
        
        start_time = time.time()
        event_id = event_info.get('event_id', 0)
        event_type = event_info.get('event_type', '')
        result = False
        
        try:
            self._total_attempts += 1
            self.logger.info(f"开始抢红包流程，事件ID: {event_id}, 类型: {event_type}")
            
            # 检查是否为无障碍事件（包含完整的位置和类型信息）
            if event_type in ['packet', 'button']:
                result = self._handle_accessibility_event(event_info, start_time, event_id)
            else:
                # 传统流程（通知监听或屏幕扫描）
                packet_position = event_info.get('position')
                result = self._handle_traditional_flow(packet_position, start_time, event_id)
            
            return result
            
        except Exception as e:
            self._failure_count += 1
            self.logger.error(f"抢红包流程异常，事件ID: {event_id}, 错误: {e}")
            return False
            
        finally:
            with self._lock:
                self._processing = False
    
    def _open_red_packet(self, position: Optional[Tuple[int, int]], event_id: int) -> bool:
        """
        打开红包
        
        Args:
            position: 红包位置坐标
            event_id: 事件ID
            
        Returns:
            是否成功
        """
        try:
            with Timer("打开红包"):
                x, y = self._get_red_packet_position(position)
                x += self.click_offset.get('x', 0)
                y += self.click_offset.get('y', 0)
                
                self.logger.debug(f"点击红包位置: ({x}, {y})")
                success = self.adb_helper.click(x, y)
                
                if success:
                    # 等待红包界面加载
                    time.sleep(0.3)
                else:
                    self.logger.error(f"点击红包失败，事件ID: {event_id}")
                
                return success
                
        except Exception as e:
            self.logger.error(f"打开红包失败，事件ID: {event_id}, 错误: {e}")
            return False
    
    def _handle_accessibility_event(self, event_info: Dict[str, Any], start_time: float, event_id: int) -> bool:
        """
        处理无障碍事件（极速模式，<20ms延迟）
        
        Args:
            event_info: 无障碍事件信息
            start_time: 开始时间
            event_id: 事件ID
            
        Returns:
            是否成功
        """
        event_type = event_info.get('event_type', '')
        position = event_info.get('position')
        latency = event_info.get('latency', 0)
        
        try:
            self.logger.info(f"处理无障碍事件，类型: {event_type}, 延迟: {latency:.2f}ms")
            
            # 直接使用事件中的位置信息进行点击，无需图像识别
            if position:
                x, y = position
                x += self.click_offset.get('x', 0)
                y += self.click_offset.get('y', 0)
                
                self.logger.info(f"无障碍模式直接点击: 位置=({x}, {y}), 文本='{event_info.get('text', '')}'")
                
                # 使用 sendevent 快速点击（<5ms）
                success = self.adb_helper.click(x, y)
                
                if success:
                    # 等待很短的时间（无障碍模式下响应很快）
                    if event_type == 'button':
                        # 开按钮点击后等待稍长
                        time.sleep(0.15)
                    else:
                        # 红包点击后等待
                        time.sleep(0.1)
                    
                    # 计算总延迟
                    total_latency = (time.time() - start_time) * 1000
                    self.logger.info(f"无障碍模式抢红包成功，事件ID: {event_id}, 总延迟: {total_latency:.2f}ms")
                    self._success_count += 1
                    return True
                else:
                    self.logger.error(f"无障碍模式点击失败，事件ID: {event_id}")
                    self._failure_count += 1
                    return False
            else:
                self.logger.error(f"无障碍事件缺少位置信息，事件ID: {event_id}")
                self._failure_count += 1
                return False
                
        except Exception as e:
            self.logger.error(f"处理无障碍事件失败，事件ID: {event_id}, 错误: {e}")
            self._failure_count += 1
            return False
    
    def _handle_traditional_flow(self, packet_position: Optional[Tuple[int, int]], start_time: float, event_id: int) -> bool:
        """
        处理传统流程（通知监听或屏幕扫描）
        
        Args:
            packet_position: 红包位置
            start_time: 开始时间
            event_id: 事件ID
            
        Returns:
            是否成功
        """
        try:
            # 步骤1：点击红包打开
            if not self._open_red_packet(packet_position, event_id):
                self._failure_count += 1
                return False
            
            # 步骤2：识别并点击"开"按钮
            if not self._click_open_button(event_id):
                self._failure_count += 1
                return False
            
            # 步骤3：等待红包打开结果
            result = self._wait_for_result(event_id)
            
            if result == 'success':
                self._success_count += 1
            elif result == 'timeout':
                self._timeout_count += 1
            else:
                self._failure_count += 1
            
            elapsed = time.time() - start_time
            self.logger.info(f"传统模式抢红包完成，事件ID: {event_id}, 结果: {result}, 耗时: {elapsed:.3f}秒")
            
            return result == 'success'
            
        except Exception as e:
            self.logger.error(f"传统流程异常，事件ID: {event_id}, 错误: {e}")
            self._failure_count += 1
            return False
    
    def _get_red_packet_position(self, position: Optional[Tuple[int, int]]) -> Tuple[int, int]:
        """
        获取红包位置坐标
        
        Args:
            position: 已知的位置（如果存在）
            
        Returns:
            坐标 (x, y)
        """
        # 如果有已知位置，直接使用
        if position and isinstance(position, tuple) and len(position) == 2:
            return position
        
        # 否则，检查是否启用备用坐标
        fallback = self.coordinates_config.get('packet_fallback', {})
        if fallback.get('enabled', False):
            x = fallback.get('x', 540)
            y = fallback.get('y', 960)
            self.logger.warning(f"使用备用红包坐标: ({x}, {y})")
            return (x, y)
        
        # 尝试通过图像识别获取位置
        try:
            screenshot = self.adb_helper.screenshot_cv()
            detected_position = self.image_matcher.find_packet(screenshot)
            
            if detected_position:
                self.logger.info(f"图像识别找到红包位置: {detected_position}")
                return detected_position
            
        except Exception as e:
            self.logger.error(f"图像识别红包位置失败: {e}")
        
        # 最后使用屏幕中心
        screen_width, screen_height = self.adb_helper.get_screen_size()
        self.logger.warning(f"使用屏幕中心位置: ({screen_width // 2}, {screen_height // 2})")
        return (screen_width // 2, screen_height // 2)
    
    def _click_open_button(self, event_id: int) -> bool:
        """
        点击"开"按钮
        
        Args:
            event_id: 事件ID
            
        Returns:
            是否成功
        """
        try:
            with Timer("点击开按钮"):
                # 获取当前屏幕截图
                screenshot = self.adb_helper.screenshot_cv()
                
                # 查找"开"按钮
                button_position = self.image_matcher.find_open_button(screenshot)
                
                if button_position:
                    x, y = button_position
                    x += self.click_offset.get('x', 0)
                    y += self.click_offset.get('y', 0)
                    
                    self.logger.debug(f"识别到开按钮位置: ({x}, {y})")
                    success = self.adb_helper.click(x, y)
                    
                    if success:
                        time.sleep(0.2)
                    
                    return success
                else:
                    # 使用备用坐标
                    fallback = self.coordinates_config.get('open_button_fallback', {})
                    if fallback.get('enabled', False):
                        x = fallback.get('x', 540)
                        y = fallback.get('y', 1400)
                        
                        self.logger.warning(f"使用备用开按钮坐标: ({x}, {y})")
                        success = self.adb_helper.click(x, y)
                        
                        if success:
                            time.sleep(0.2)
                        
                        return success
                    else:
                        self.logger.error(f"未找到开按钮，事件ID: {event_id}")
                        return False
                
        except Exception as e:
            self.logger.error(f"点击开按钮失败，事件ID: {event_id}, 错误: {e}")
            return False
    
    def _wait_for_result(self, event_id: int) -> str:
        """
        等待红包打开结果
        
        Args:
            event_id: 事件ID
            
        Returns:
            结果 ('success', 'failure', 'timeout')
        """
        deadline = time.time() + self.operation_timeout
        
        while time.time() < deadline:
            try:
                # 获取当前屏幕截图
                screenshot = self.adb_helper.screenshot_cv()
                
                # 检查"开"按钮是否还在（说明还没打开）
                button_position = self.image_matcher.find_open_button(screenshot)
                
                if not button_position:
                    # 按钮消失了，说明红包已打开
                    self.logger.info(f"红包已打开成功，事件ID: {event_id}")
                    return 'success'
                
                time.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"等待红包结果时发生错误: {e}")
                time.sleep(0.1)
        
        self.logger.warning(f"等待红包结果超时，事件ID: {event_id}")
        return 'timeout'
    
    def is_processing(self) -> bool:
        """
        检查是否有任务在处理
        
        Returns:
            是否正在处理
        """
        with self._lock:
            return self._processing
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        success_rate = self._success_count / self._total_attempts if self._total_attempts > 0 else 0
        
        return {
            'total_attempts': self._total_attempts,
            'success_count': self._success_count,
            'failure_count': self._failure_count,
            'timeout_count': self._timeout_count,
            'success_rate': success_rate,
            'processing': self.is_processing()
        }
    
    def reset_statistics(self) -> None:
        """重置统计信息"""
        self._total_attempts = 0
        self._success_count = 0
        self._failure_count = 0
        self._timeout_count = 0
        self.logger.info("自动化统计信息已重置")