"""
超快监控器（仅检测金色按钮 - 最简单可靠）

策略：
- 只检测金色"开"按钮
- 不检测红包卡片颜色（会变化）
- 金色按钮是最稳定的特征
"""

import time
import cv2
import numpy as np
from ..utils.adb_helper import ADBHelper
from ..utils.logger import global_logger


class UltraFastChatMonitor:
    """超快监控器（仅金色按钮）"""
    
    def __init__(self, adb_helper: ADBHelper, config: dict):
        self.adb_helper = adb_helper
        self.logger = global_logger.get_logger()
        
        # ROI配置
        roi = config.get('direct_chat_monitor', {}).get('chat_window_roi', {})
        self.x1 = roi.get('x_min', 30)
        self.y1 = roi.get('y_min', 500)
        self.x2 = roi.get('x_max', 650)
        self.y2 = roi.get('y_max', 1850)
        
        # 性能配置
        self.downsample = 0.25
        self.scan_interval = 0.02
        
        # 金色按钮阈值（HSV，放宽范围）
        # 包含金色、橙黄色
        self.gold_lower = np.array([15, 150, 180], dtype=np.uint8)  # 放宽
        self.gold_upper = np.array([40, 255, 255], dtype=np.uint8)
        
        # 金色按钮特征（放宽）
        self.min_button_area = 30      # 降低最小面积
        self.max_button_area = 600     # 提高最大面积
        self.min_circularity = 0.35    # 降低圆形度要求 (was 0.5)
        
        # 统计
        self._scan_count = 0
        self._detect_count = 0
        self._last_click_time = {}
        
        # 形态学核
        self.kernel = np.ones((3, 3), np.uint8)
        
        self.logger.info(f"金色按钮监控器初始化 | ROI: ({self.x1},{self.y1})-({self.x2},{self.y2})")
    
    def detect_and_click(self) -> bool:
        """检测金色按钮并点击"""
        try:
            start = time.perf_counter()
            self._scan_count += 1
            
            # 1. 截图
            screenshot = self.adb_helper.screenshot_cv()
            if screenshot is None:
                return False
            
            # 2. 提取ROI
            roi = screenshot[self.y1:self.y2, self.x1:self.x2]
            
            # 3. 下采样
            small = cv2.resize(roi, None, 
                              fx=self.downsample, 
                              fy=self.downsample,
                              interpolation=cv2.INTER_LINEAR)
            
            # 4. 转换到HSV
            small_hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
            
            # 5. 检测金色区域
            gold_mask = cv2.inRange(small_hsv, self.gold_lower, self.gold_upper)
            
            # 5.1 形态学闭运算（填充内部孔洞，如文字）
            gold_mask = cv2.morphologyEx(gold_mask, cv2.MORPH_CLOSE, self.kernel)
            
            # 调试：每20次输出一次金色像素数
            gold_pixels = np.sum(gold_mask > 0)
            if self._scan_count % 20 == 0:
                self.logger.info(f"扫描#{self._scan_count} | 金色像素: {gold_pixels}")
            
            # 6. 查找contours
            contours, _ = cv2.findContours(gold_mask, cv2.RETR_EXTERNAL, 
                                          cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                return False
            
            # 7. 查找符合按钮特征的区域
            valid_buttons = []
            for contour in contours:
                area = cv2.contourArea(contour)
                
                # 面积过滤
                if area < self.min_button_area or area > self.max_button_area:
                    # if area > 10: self.logger.debug(f"忽略轮廓: 面积={area:.1f} 不在范围[{self.min_button_area}, {self.max_button_area}]")
                    continue
                
                # 圆形度验证（放宽）
                perimeter = cv2.arcLength(contour, True)
                if perimeter == 0:
                    continue
                circularity = 4 * np.pi * area / (perimeter * perimeter)
                
                if circularity < self.min_circularity:
                    # self.logger.debug(f"忽略轮廓: 圆形度={circularity:.2f} < {self.min_circularity}")
                    continue
                
                # 获取中心点
                M = cv2.moments(contour)
                if M["m00"] == 0:
                    continue
                
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])
                
                valid_buttons.append((cx, cy, area, circularity))
            
            if not valid_buttons:
                if gold_pixels > 100 and self._scan_count % 20 == 0:  # 有金色但形状不符
                    self.logger.info(f"有金色像素({gold_pixels})但未检测到按钮。可能原因：面积或形状不符。")
                return False
            
            # 8. 选择最上方的按钮（最新红包）
            valid_buttons.sort(key=lambda b: b[1])  # 按y排序
            cx, cy, area, circularity = valid_buttons[0]
            
            # 转换回原图坐标
            scale = int(1 / self.downsample)
            final_x = self.x1 + cx * scale
            final_y = self.y1 + cy * scale
            
            # 9. 防重复点击
            position_key = f"{final_x//20}_{final_y//20}"
            current_time = time.time()
            
            if position_key in self._last_click_time:
                time_diff = current_time - self._last_click_time[position_key]
                if time_diff < 3.0:
                    return False
            
            # 10. 点击
            self.adb_helper.tap(final_x, final_y, fast=True)
            
            self._last_click_time[position_key] = current_time
            self._detect_count += 1
            
            elapsed = (time.perf_counter() - start) * 1000
            
            self.logger.info(f"⚡ 金色按钮！位置:({final_x},{final_y}) | "
                           f"面积:{int(area*scale*scale)} | "
                           f"圆形度:{circularity:.2f} | 耗时:{elapsed:.1f}ms")
            return True
            
        except Exception as e:
            self.logger.error(f"检测失败: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            return False
    
    def get_statistics(self) -> dict:
        return {
            'scan_count': self._scan_count,
            'detect_count': self._detect_count
        }
