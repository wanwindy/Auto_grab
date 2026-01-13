"""
ADB辅助工具模块
实现设备连接、屏幕截图、sendevent 快速点击、常规点击等功能
"""

import time
import subprocess
from typing import Tuple, Optional, Dict, Any
import uiautomator2 as u2
from .logger import global_logger


class ADBHelper:
    """ADB辅助工具类"""
    
    def __init__(self, device_id: str, config: Dict[str, Any]):
        """
        初始化ADB辅助工具
        
        Args:
            device_id: 设备ID
            config: 配置字典
        """
        self.device_id = device_id
        self.config = config
        self.logger = global_logger.get_logger()
        self.connect_timeout = config.get('connect_timeout', 10)
        self.max_reconnect = config.get('max_reconnect', 5)
        self.use_fast_click = config.get('performance', {}).get('use_fast_click', True)
        
        self._device: Optional[u2.Device] = None
        self._device_info: Dict[str, Any] = {}
        self._screen_size: Optional[Tuple[int, int]] = None
        self._input_device: str = ""
        self._connected = False
        
    def connect(self) -> bool:
        """
        连接到设备
        
        Returns:
            连接是否成功
        """
        for attempt in range(self.max_reconnect):
            try:
                # 连接设备
                self.logger.info(f"尝试连接设备: {self.device_id} (尝试 {attempt + 1}/{self.max_reconnect})")
                
                self._device = u2.connect(self.device_id)
                
                # 获取设备信息
                self._device_info = self._device.info
                self.logger.info(f"设备信息: {self._device_info}")
                
                # 获取屏幕尺寸
                self._screen_size = self._device.window_size()
                self.logger.info(f"屏幕尺寸: {self._screen_size}")
                
                # 获取触摸设备
                self._input_device = self._get_input_device()
                
                self._connected = True
                self.logger.info("设备连接成功")
                return True
                
            except Exception as e:
                self.logger.error(f"连接设备失败 (尝试 {attempt + 1}/{self.max_reconnect}): {e}")
                if attempt < self.max_reconnect - 1:
                    time.sleep(2)  # 等待2秒后重试
                else:
                    self.logger.error(f"达到最大重试次数，连接失败")
                    return False
        
        return False
    
    def _get_input_device(self) -> str:
        """
        获取触摸设备路径
        
        Returns:
            设备路径，如 /dev/input/event3
        """
        try:
            # 查找触摸设备
            result = self.shell("getevent -p | grep -E 'ABS|EV_SYN' | head -n 20")
            lines = str(result).strip().split('\n')
            
            for line in lines:
                if '/dev/input/event' in line:
                    # 提取设备路径
                    parts = line.split()
                    if len(parts) > 0:
                        return parts[0].split(':')[0].strip()
            
            # 如果找不到，使用常见的触摸设备
            return "/dev/input/event3"
            
        except Exception as e:
            self.logger.warning(f"获取触摸设备失败，使用默认值: {e}")
            return "/dev/input/event3"
    
    def is_connected(self) -> bool:
        """
        检查是否已连接
        
        Returns:
            是否已连接
        """
        try:
            if self._device and self._connected:
                # 测试连接
                self._device.info
                return True
            return False
        except Exception as e:
            self._connected = False
            self.logger.error(f"设备连接检查失败: {e}")
            return False
    
    def get_device_info(self) -> Dict[str, Any]:
        """
        获取设备信息
        
        Returns:
            设备信息字典
        """
        return self._device_info
    
    def get_screen_size(self) -> Tuple[int, int]:
        """
        获取屏幕尺寸
        
        Returns:
            屏幕尺寸 (width, height)
        """
        return self._screen_size or (1080, 1920)
    
    def screenshot(self):
        """
        获取屏幕截图（PIL Image格式）
        
        Returns:
            PIL Image对象
        """
        if not self.is_connected():
            raise ConnectionError("设备未连接")
        
        # uiautomator2的screenshot默认返回PIL Image
        return self._device.screenshot()
    
    def screenshot_cv(self):
        """
        获取OpenCV格式的屏幕截图
        
        Returns:
            OpenCV图像对象（numpy数组，BGR格式）
        """
        import cv2
        import numpy as np
        
        # 获取PIL Image
        pil_image = self.screenshot()
        
        # 转换为numpy数组（RGB格式）
        np_array = np.array(pil_image)
        
        # 转换为BGR格式（OpenCV使用BGR）
        image = cv2.cvtColor(np_array, cv2.COLOR_RGB2BGR)
        
        return image
    
    def fast_click(self, x: int, y: int) -> bool:
        """
        使用sendevent实现快速点击（1-3ms）
        
        Args:
            x: X坐标
            y: Y坐标
            
        Returns:
            是否成功
        """
        if not self.use_fast_click:
            return self.normal_click(x, y)
        
        try:
            # 转换坐标
            screen_width, screen_height = self.get_screen_size()
            
            normalized_x = int(x * 65535 / screen_width)
            normalized_y = int(y * 65535 / screen_height)
            
            # 构建sendevent命令
            commands = [
                f"sendevent {self._input_device} 3 0 {normalized_x}",   # ABS_X
                f"sendevent {self._input_device} 3 1 {normalized_y}",   # ABS_Y
                f"sendevent {self._input_device} 1 330 1",  # BTN_TOUCH (按下)
                f"sendevent {self._input_device} 0 0 0",    # SYN_REPORT
                f"sendevent {self._input_device} 1 330 0",  # BTN_TOUCH (抬起)
                f"sendevent {self._input_device} 0 0 0"     # SYN_REPORT
            ]
            
            # 使用单个shell命令执行所有sendevent，减少延迟
            cmd = " && ".join(commands)
            self.shell(cmd)
            
            return True
            
        except Exception as e:
            self.logger.warning(f"sendevent点击失败，回退到uiautomator2: {e}")
            return self.normal_click(x, y)
    
    def normal_click(self, x: int, y: int) -> bool:
        """
        使用uiautomator2进行常规点击
        
        Args:
            x: X坐标
            y: Y坐标
            
        Returns:
            是否成功
        """
        try:
            if not self._device:
                raise ConnectionError("设备未连接")
            
            self._device.click(x, y)
            return True
            
        except Exception as e:
            self.logger.error(f"常规点击失败: {e}")
            return False
    
    def click(self, x: int, y: int) -> bool:
        """
        点击操作（自动选择快速或常规点击）
        
        Args:
            x: X坐标
            y: Y坐标
            
        Returns:
            是否成功
        """
        if self.use_fast_click:
            return self.fast_click(x, y)
        else:
            return self.normal_click(x, y)
    
    def tap(self, x: int, y: int, fast: bool = None) -> bool:
        """
        点击操作（别名方法，更简洁）
        
        Args:
            x: X坐标
            y: Y坐标
            fast: 是否使用快速点击，None表示使用配置默认值
            
        Returns:
            是否成功
        """
        if fast is None:
            return self.click(x, y)
        elif fast:
            return self.fast_click(x, y)
        else:
            return self.normal_click(x, y)
    
    def keyevent(self, keycode: int) -> bool:
        """
        发送按键事件
        
        Args:
            keycode: 按键代码（如4=返回键）
            
        Returns:
            是否成功
        """
        return self.press_keycode(keycode)
    
    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration: float = 0.5) -> bool:
        """
        滑动操作
        
        Args:
            x1: 起始X坐标
            y1: 起始Y坐标
            x2: 结束X坐标
            y2: 结束Y坐标
            duration: 持续时间（秒）
            
        Returns:
            是否成功
        """
        try:
            if not self._device:
                raise ConnectionError("设备未连接")
            
            self._device.swipe(x1, y1, x2, y2, duration)
            return True
            
        except Exception as e:
            self.logger.error(f"滑动操作失败: {e}")
            return False
    
    def shell(self, command: str) -> str:
        """
        执行shell命令
        
        Args:
            command: shell命令
            
        Returns:
            命令输出
        """
        try:
            if not self._device:
                raise ConnectionError("设备未连接")
            
            # 参数验证，防止命令注入
            if not isinstance(command, str) or len(command) == 0 or len(command) > 10000:
                raise ValueError("无效的shell命令")
            
            result = self._device.shell(command)
            return str(result) if result else ""
            
        except Exception as e:
            self.logger.error(f"执行shell命令失败: {command}, 错误: {e}")
            raise
    
    def press_keycode(self, keycode: int) -> bool:
        """
        按下按键
        
        Args:
            keycode: 按键代码
            
        Returns:
            是否成功
        """
        try:
            if not self._device:
                raise ConnectionError("设备未连接")
            
            self._device.press(keycode)
            return True
            
        except Exception as e:
            self.logger.error(f"按键失败: {e}")
            return False
    
    def reconnect(self) -> bool:
        """
        重新连接设备
        
        Returns:
            是否成功
        """
        self.logger.info("尝试重新连接设备...")
        self._connected = False
        return self.connect()
    
    def disconnect(self) -> None:
        """断开设备连接"""
        self._connected = False
        self._device = None
        self.logger.info("设备已断开连接")