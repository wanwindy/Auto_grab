"""
屏幕监视器模块
实现周期性屏幕扫描功能，使用图像识别检测屏幕上是否有红包图标
"""

import time
import threading
from typing import Callable, Optional, Dict, Any, Tuple
from ..utils.adb_helper import ADBHelper
from ..utils.image_matcher import ImageMatcher
from ..utils.logger import global_logger


class ScreenMonitor:
    """屏幕监视器"""
    
    def __init__(self, adb_helper: ADBHelper, image_matcher: ImageMatcher, config: Dict[str, Any]):
        """
        初始化屏幕监视器
        
        Args:
            adb_helper: ADB辅助工具实例
            image_matcher: 图像匹配器实例
            config: 监测配置字典
        """
        self.adb_helper = adb_helper
        self.image_matcher = image_matcher
        self.config = config
        self.logger = global_logger.get_logger()
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable] = None
        
        # 扫描间隔（秒）
        self.scan_interval = config.get('scan_interval', 0.1)
        self._min_scan_interval = 0.05
        self._max_scan_interval = 2.0
        self._current_scan_interval = self.scan_interval
        
        # 扫描区域（x1, y1, x2, y2），None 表示全屏扫描
        self._scan_region = None
        
        # 动态调整参数
        self._consecutive_no_detect_count = 0
        self._adaptive_scan_enabled = config.get('adaptive_scan', True)
        
        # 检测历史缓存
        self._detected_positions: list = []
        self._max_cache_size = 10
        
        # 最小检测间隔（秒），避免快速重复检测同一位置
        self._min_detect_interval = 0.5
        self._last_detect_time = 0.0
        
        # 统计信息
        self._scan_count = 0
        self._detect_count = 0
        self._scan_start_time = 0.0
    
    def start(self, callback: Callable) -> bool:
        """
        启动屏幕监视器
        
        Args:
            callback: 红包检测回调函数，接收position_info参数
            
        Returns:
            是否成功启动
        """
        if self._running:
            self.logger.warning("屏幕监视器已在运行")
            return False
        
        self._callback = callback
        self._running = True
        self._scan_start_time = time.time()
        self._thread = threading.Thread(target=self._scan_loop, daemon=True)
        self._thread.start()
        
        self.logger.info(f"屏幕监视器已启动，扫描间隔: {self.scan_interval}秒")
        return True
    
    def stop(self) -> None:
        """停止屏幕监视器"""
        if not self._running:
            return
        
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        
        # 输出统计信息
        elapsed = time.time() - self._scan_start_time
        self.logger.info(
            f"屏幕监视器已停止，扫描次数: {self._scan_count}, "
            f"检测次数: {self._detect_count}, "
            f"运行时间: {elapsed:.1f}秒"
        )
    
    def _scan_loop(self) -> None:
        """扫描循环"""
        self.logger.info("屏幕扫描循环已开始")
        
        while self._running:
            try:
                # 检查设备连接
                if not self.adb_helper.is_connected():
                    self.logger.warning("设备未连接，等待重新连接...")
                    time.sleep(2.0)
                    continue
                
                # 执行扫描
                self._scan_screen()
                
                # 等待下一次扫描（使用动态调整的间隔）
                time.sleep(self._current_scan_interval)
                
            except Exception as e:
                self.logger.error(f"屏幕扫描循环发生错误: {e}")
                time.sleep(1.0)
    
    def _scan_screen(self) -> Optional[Tuple[int, int]]:
        """
        扫描屏幕查找红包
        
        Returns:
            红包位置坐标 (x, y)，未找到返回 None
        """
        self._scan_count += 1
        
        try:
            # 获取屏幕截图
            screenshot = self.adb_helper.screenshot_cv()
            
            if screenshot is None:
                self.logger.error("获取屏幕截图失败")
                return None
            
            # 查找红包
            position = self.image_matcher.find_packet(screenshot, region=self._scan_region)
            
            if position:
                self._detect_count += 1
                self._consecutive_no_detect_count = 0
                
                # 动态调整扫描间隔：检测到时，使用较快扫描
                if self._adaptive_scan_enabled:
                    self._current_scan_interval = self._min_scan_interval
                
                # 检查是否为新检测到的位置
                current_time = time.time()
                if current_time - self._last_detect_time >= self._min_detect_interval:
                    self._last_detect_time = current_time
                    
                    # 添加到缓存
                    self._detected_positions.append({
                        'position': position,
                        'timestamp': current_time
                    })
                    
                    # 限制缓存大小
                    if len(self._detected_positions) > self._max_cache_size:
                        self._detected_positions.pop(0)
                    
                    self.logger.info(f"屏幕扫描检测到红包: 位置{position}")
                    
                    # 触发回调
                    if self._callback:
                        try:
                            self._callback({
                                'source': 'screen_scan',
                                'position': position,
                                'timestamp': current_time,
                                'scan_count': self._scan_count,
                                'detect_count': self._detect_count
                            })
                        except Exception as e:
                            self.logger.error(f"回调函数执行失败: {e}")
                else:
                    self.logger.debug(f"忽略重复检测，距离上次检测: {current_time - self._last_detect_time:.2f}秒")
                
                return position
            else:
                # 动态调整扫描间隔：连续未检测到时，减慢扫描频率
                if self._adaptive_scan_enabled:
                    self._consecutive_no_detect_count += 1
                    if self._consecutive_no_detect_count > 10:
                        # 10次未检测到，减慢扫描
                        self._current_scan_interval = min(
                            self._current_scan_interval * 1.1,
                            self._max_scan_interval
                        )
            
            return None
            
        except Exception as e:
            self.logger.error(f"扫描屏幕失败: {e}")
            return None
    
    def set_scan_region(self, region: Optional[Tuple[int, int, int, int]]) -> None:
        """
        设置扫描区域
        
        Args:
            region: 扫描区域 (x1, y1, x2, y2)，None 表示全屏扫描
        """
        self._scan_region = region
        if region:
            self.logger.info(f"扫描区域已设置为: {region}")
        else:
            self.logger.info("扫描区域已设置为全屏")
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        elapsed = time.time() - self._scan_start_time if self._scan_start_time > 0 else 0
        
        return {
            'scan_count': self._scan_count,
            'detect_count': self._detect_count,
            'detect_rate': self._detect_count / self._scan_count if self._scan_count > 0 else 0,
            'scan_interval': self.scan_interval,
            'elapsed_time': elapsed,
            'avg_scan_time': elapsed / self._scan_count if self._scan_count > 0 else 0
        }
    
    def reset_statistics(self) -> None:
        """重置统计信息"""
        self._scan_count = 0
        self._detect_count = 0
        self._scan_start_time = time.time()
        self.logger.info("统计信息已重置")
    
    def clear_history(self) -> None:
        """清空检测历史"""
        self._detected_positions.clear()
        self.logger.debug("检测历史已清空")
    
    def get_history(self, count: int = 10) -> list:
        """
        获取检测历史
        
        Args:
            count: 返回的条目数量
            
        Returns:
            检测历史列表
        """
        return self._detected_positions[-count:]
    
    def is_running(self) -> bool:
        """
        检查是否正在运行
        
        Returns:
            是否正在运行
        """
        return self._running
    
    def force_scan(self) -> Optional[Tuple[int, int]]:
        """
        强制执行一次扫描（不等待循环）
        
        Returns:
            红包位置坐标，未找到返回 None
        """
        return self._scan_screen()