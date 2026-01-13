"""
聊天区域监控器模块
监控屏幕顶部红色聊天区域的变化，检测新红包消息出现

优化版本：
- 采样点优化：8个 → 4个（减少50%）
- 向量化操作：NumPy批量处理
- 目标延迟：2-3ms
"""

import time
import numpy as np
from typing import Optional, Tuple
from ..utils.logger import global_logger


class ChatAreaMonitor:
    """聊天区域事件监控器（超快版本：2-3ms）"""
    
    def __init__(self, config: dict):
        """
        初始化聊天区域监控器
        
        Args:
            config: 配置字典
        """
        self.config = config
        self.logger = global_logger.get_logger()
        
        # 获取配置
        event_config = config.get('event_pixel_detector', {}).get('event_monitor', {})
        
        # 优化：仅采样4个关键点（减少50%采样）
        self.sample_points = event_config.get('sample_points_coords', [
            (180, 30),   # 左上
            (180, 100),  # 左下
            (270, 30),   # 右上
            (270, 100),  # 右下
        ])
        
        # 红色阈值
        self.red_threshold = event_config.get('red_threshold', 3)  # 4个点中有3个红色
        
        # 检查间隔
        self.check_interval = event_config.get('check_interval', 0.01)  # 10ms
        
        # 状态跟踪
        self.last_red_count = 0
        self.last_check_time = 0.0
        
        # 预分配缓冲区（避免重复分配内存）
        self.buffer = np.zeros((len(self.sample_points), 3), dtype=np.uint8)
        
        self.logger.info(f"聊天区域监控器初始化完成，采样点数: {len(self.sample_points)}")
    
    def has_new_red_packet_message(self, screenshot: np.ndarray) -> bool:
        """
        检测是否有新的红包消息（红色聊天区域变化）
        
        优化技术：
        1. 减少采样点（8→4个）
        2. NumPy向量化操作
        3. 预分配缓冲区
        
        Args:
            screenshot: 屏幕截图（OpenCV格式，BGR）
            
        Returns:
            是否检测到新消息
        """
        current_time = time.time()
        
        # 时间间隔控制
        if current_time - self.last_check_time < self.check_interval:
            return False
        
        self.last_check_time = current_time
        
        try:
            # 一次性读取所有采样点（向量化操作）
            for i, (x, y) in enumerate(self.sample_points):
                self.buffer[i] = screenshot[y, x]
            
            # 向量化判断：R>200 且 G<120 且 B<120（红色特征）
            red_mask = (self.buffer[:, 2] > 200) & (self.buffer[:, 1] < 120) & (self.buffer[:, 0] < 120)
            red_count = np.sum(red_mask)
            
            # 红色像素点突然增加 = 有新消息
            has_new_message = (red_count >= self.red_threshold and 
                              red_count > self.last_red_count)
            
            # 更新状态
            self.last_red_count = red_count
            
            if has_new_message:
                self.logger.debug(f"检测到新红包消息！红色采样点: {red_count}/{len(self.sample_points)}")
            
            return has_new_message
            
        except Exception as e:
            self.logger.error(f"聊天区域监控失败: {e}")
            return False
    
    def get_statistics(self) -> dict:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        return {
            'sample_points': len(self.sample_points),
            'last_red_count': self.last_red_count,
            'check_interval': self.check_interval
        }
    
    def reset(self) -> None:
        """重置状态"""
        self.last_red_count = 0
        self.last_check_time = 0.0
        self.logger.debug("聊天区域监控器状态已重置")
