"""
快速像素检测器模块
使用优化的图像处理技术快速定位红包和"开"按钮

优化技术：
- 1/8激进下采样（速度提升64倍）
- 两阶段检测（粗扫描+精定位）
- ROI限制（仅扫描红包可能区域）
- RGB直接判断（避免HSV转换）

目标延迟：15-25ms
"""

import cv2
import numpy as np
from typing import Optional, Tuple
from ..utils.logger import global_logger


class FastPixelDetector:
    """快速像素检测器（优化版本：15-25ms）"""
    
    def __init__(self, config: dict):
        """
        初始化快速像素检测器
        
        Args:
            config: 配置字典
        """
        self.config = config
        self.logger = global_logger.get_logger()
        
        # 获取配置
        pixel_config = config.get('event_pixel_detector', {}).get('pixel_detector', {})
        
        # ROI区域（聊天界面中红包卡片的范围）
        roi = pixel_config.get('roi', {})
        self.roi = (
            roi.get('x_min', 80),
            roi.get('y_min', 300),
            roi.get('x_max', 350),
            roi.get('y_max', 600)
        )
        
        # 下采样因子（优化：1/8激进下采样）
        self.downsample_factor = pixel_config.get('downsample_factor', 0.125)
        
        # 颜色阈值（RGB直接判断，避免HSV转换）
        # 粉红色红包背景
        pink_color = pixel_config.get('red_packet_color', {})
        self.pink_lower = np.array([
            pink_color.get('b_min', 150),
            pink_color.get('g_min', 50),
            pink_color.get('r_min', 200)
        ], dtype=np.uint8)
        self.pink_upper = np.array([
            pink_color.get('b_max', 255),
            pink_color.get('g_max', 150),
            pink_color.get('r_max', 255)
        ], dtype=np.uint8)
        
        # 金黄色"开"按钮
        gold_color = pixel_config.get('open_button_color', {})
        self.gold_lower = np.array([
            gold_color.get('b_min', 100),
            gold_color.get('g_min', 150),
            gold_color.get('r_min', 200)
        ], dtype=np.uint8)
        self.gold_upper = np.array([
            gold_color.get('b_max', 150),
            gold_color.get('g_max', 220),
            gold_color.get('r_max', 255)
        ], dtype=np.uint8)
        
        # 性能配置
        self.max_detection_time = pixel_config.get('max_detection_time', 50)  # 50ms超时
        
        self.logger.info(f"快速像素检测器初始化完成，ROI: {self.roi}, 下采样: {self.downsample_factor}")
    
    def locate_red_packet(self, screenshot: np.ndarray) -> Optional[Tuple[int, int]]:
        """
        定位红包"开"按钮位置（两阶段优化检测）
        
        Stage 1: 粗检测 - 1/8下采样，快速找到粉红色区域（5-8ms）
        Stage 2: 精定位 - 在粗检测区域周围精确定位金色按钮（8-12ms）
        
        总延迟：15-20ms
        
        Args:
            screenshot: 完整屏幕截图
            
        Returns:
            红包"开"按钮的坐标 (x, y)，未找到返回 None
        """
        try:
            import time
            start_time = time.time()
            
            # 提取ROI区域
            x1, y1, x2, y2 = self.roi
            roi_img = screenshot[y1:y2, x1:x2].copy()
            
            # ===== Stage 1: 粗检测（1/8下采样） =====
            # 使用INTER_NEAREST最快插值
            tiny = cv2.resize(roi_img, None, 
                            fx=self.downsample_factor, 
                            fy=self.downsample_factor,
                            interpolation=cv2.INTER_NEAREST)
            
            # RGB直接判断（避免HSV转换，节省3-5ms）
            pink_mask = cv2.inRange(tiny, self.pink_lower, self.pink_upper)
            
            # 查找连通区域
            contours, _ = cv2.findContours(pink_mask, cv2.RETR_EXTERNAL, 
                                         cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                self.logger.debug("未检测到粉红色红包区域")
                return None
            
            # 找到最大连通区域（红包卡片）
            largest = max(contours, key=cv2.contourArea)
            M = cv2.moments(largest)
            
            if M["m00"] == 0:
                return None
            
            # 粗略中心位置
            cx_tiny = int(M["m10"] / M["m00"])
            cy_tiny = int(M["m01"] / M["m00"])
            
            # ===== Stage 2: 精确定位 =====
            # 转换回原ROI坐标
            scale = int(1 / self.downsample_factor)
            cx = cx_tiny * scale
            cy = cy_tiny * scale
            
            # 在粗检测位置周围小区域内精确扫描（40x40像素）
            margin = 20
            precise_y1 = max(0, cy - margin)
            precise_y2 = min(roi_img.shape[0], cy + margin)
            precise_x1 = max(0, cx - margin)
            precise_x2 = min(roi_img.shape[1], cx + margin)
            
            precise_roi = roi_img[precise_y1:precise_y2, precise_x1:precise_x2]
            
            # 在精确ROI内查找金色"开"按钮
            gold_pos = self._find_gold_button(precise_roi)
            
            if gold_pos:
                # 转换回完整屏幕坐标
                final_x = x1 + precise_x1 + gold_pos[0]
                final_y = y1 + precise_y1 + gold_pos[1]
                
                elapsed = (time.time() - start_time) * 1000
                self.logger.info(f"成功定位红包按钮: ({final_x}, {final_y}), 耗时: {elapsed:.2f}ms")
                
                return (final_x, final_y)
            
            self.logger.debug("未找到金色\"开\"按钮")
            return None
            
        except Exception as e:
            self.logger.error(f"像素检测失败: {e}")
            return None
    
    def _find_gold_button(self, small_roi: np.ndarray) -> Optional[Tuple[int, int]]:
        """
        在小区域内查找金色"开"按钮
        
        Args:
            small_roi: 小区域图像（40x40左右）
            
        Returns:
            按钮相对位置 (x, y)
        """
        try:
            # 金色检测
            gold_mask = cv2.inRange(small_roi, self.gold_lower, self.gold_upper)
            
            # 查找金色像素的中心点
            y_indices, x_indices = np.where(gold_mask > 0)
            
            if len(x_indices) > 10:  # 至少10个像素点
                # 计算质心
                center_x = int(np.mean(x_indices))
                center_y = int(np.mean(y_indices))
                
                self.logger.debug(f"找到金色区域，中心: ({center_x}, {center_y})")
                return (center_x, center_y)
            
            return None
            
        except Exception as e:
            self.logger.error(f"查找金色按钮失败: {e}")
            return None
    
    def get_statistics(self) -> dict:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        return {
            'roi': self.roi,
            'downsample_factor': self.downsample_factor,
            'max_detection_time': self.max_detection_time
        }
