"""
图像匹配工具模块
基于 OpenCV 实现模板匹配功能，支持多尺度匹配、区域扫描、预加载模板等
"""

import time
from pathlib import Path
from typing import Tuple, Optional, Dict, Any, List
import cv2
import numpy as np
from .logger import global_logger


class ImageMatcher:
    """图像匹配器"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化图像匹配器
        
        Args:
            config: 图像配置字典
        """
        self.config = config
        self.logger = global_logger.get_logger()
        
        # 匹配阈值
        self.match_threshold = config.get('match_threshold', 0.8)
        self.open_button_threshold = config.get('open_button_threshold', 0.85)
        
        # 多尺度匹配配置
        self.enable_multi_scale = config.get('enable_multi_scale', True)
        self.scale_factors = config.get('scale_factors', [0.8, 1.0, 1.2])
        
        # 预加载配置
        self.preload_images = config.get('performance', {}).get('preload_images', True)
        self.log_image_match = config.get('logging', {}).get('log_image_match', False)
        
        # 缓存配置
        self.screenshot_cache_size = config.get('performance', {}).get('screenshot_cache_size', 3)
        self._screenshot_cache: List = []
        
        # 模板图像缓存
        self._templates: Dict[str, np.ndarray] = {}
        
        # 连续失败计数器
        self._failure_count: Dict[str, int] = {}
        
        # 如果启用预加载，则加载模板
        if self.preload_images:
            self._preload_templates()
    
    def _preload_templates(self) -> None:
        """预加载所有模板图像"""
        try:
            packet_template_path = Path(self.config.get('packet_template', 'templates/packet_icon.png'))
            open_button_template_path = Path(self.config.get('open_button_template', 'templates/open_button.png'))
            
            if packet_template_path.exists():
                self._templates['packet'] = cv2.imread(str(packet_template_path), cv2.IMREAD_COLOR)
                self.logger.info(f"预加载红包模板: {packet_template_path}")
            else:
                self.logger.warning(f"红包模板文件不存在: {packet_template_path}")
            
            if open_button_template_path.exists():
                self._templates['open_button'] = cv2.imread(str(open_button_template_path), cv2.IMREAD_COLOR)
                self.logger.info(f"预加载开按钮模板: {open_button_template_path}")
            else:
                self.logger.warning(f"开按钮模板文件不存在: {open_button_template_path}")
                
        except Exception as e:
            self.logger.error(f"预加载模板失败: {e}")
    
    def _load_template(self, template_type: str) -> Optional[np.ndarray]:
        """
        加载指定类型的模板图像
        
        Args:
            template_type: 模板类型 ('packet' 或 'open_button')
            
        Returns:
            模板图像数组，失败返回 None
        """
        # 如果已缓存，直接返回
        if template_type in self._templates:
            return self._templates[template_type]
        
        try:
            template_path = Path(self.config.get(f'{template_type}_template', ''))
            if not template_path.exists():
                self.logger.error(f"模板文件不存在: {template_path}")
                return None
            
            template = cv2.imread(str(template_path), cv2.IMREAD_COLOR)
            if template is None:
                self.logger.error(f"无法加载模板文件: {template_path}")
                return None
            
            # 缓存模板
            self._templates[template_type] = template
            return template
            
        except Exception as e:
            self.logger.error(f"加载模板失败: {e}")
            return None
    
    def match_template(
        self,
        image: np.ndarray,
        template_type: str,
        region: Optional[Tuple[int, int, int, int]] = None,
        threshold: Optional[float] = None
    ) -> Optional[Tuple[int, int]]:
        """
        在图像中匹配模板
        
        Args:
            image: 目标图像
            template_type: 模板类型 ('packet' 或 'open_button')
            region: 搜索区域 (x1, y1, x2, y2)，None 表示全图搜索
            threshold: 匹配阈值，None 表示使用默认值
            
        Returns:
            匹配中心坐标 (x, y)，未找到返回 None
        """
        # 确定匹配阈值
        if template_type == 'open_button':
            match_threshold = threshold or self.open_button_threshold
        else:
            match_threshold = threshold or self.match_threshold
        
        # 加载模板
        template = self._load_template(template_type)
        if template is None:
            self.logger.error(f"无法加载模板: {template_type}")
            return None
        
        # 限制搜索区域
        if region:
            x1, y1, x2, y2 = region
            search_image = image[y1:y2, x1:x2]
        else:
            search_image = image
            x1, y1 = 0, 0
        
        # 如果搜索区域比模板小，直接返回
        if search_image.shape[0] < template.shape[0] or search_image.shape[1] < template.shape[1]:
            if self.log_image_match:
                self.logger.debug(f"搜索区域 ({search_image.shape}) 小于模板 ({template.shape})")
            self._increment_failure(template_type)
            return None
        
        # 执行匹配
        result = self._perform_match(search_image, template, match_threshold)
        
        if result is None:
            self._increment_failure(template_type)
            if self.log_image_match:
                self.logger.debug(f"{template_type} 模板匹配失败，阈值: {match_threshold}")
            return None
        
        # 计算中心坐标（考虑区域偏移）
        x, y, score = result
        center_x = x + template.shape[1] // 2 + x1
        center_y = y + template.shape[0] // 2 + y1
        
        # 重置失败计数器
        self._reset_failure(template_type)
        
        if self.log_image_match:
            self.logger.info(f"{template_type} 模板匹配成功: 位置({center_x}, {center_y}), 得分: {score:.3f}")
        
        return (center_x, center_y)
    
    def _perform_match(
        self,
        image: np.ndarray,
        template: np.ndarray,
        threshold: float
    ) -> Optional[Tuple[int, int, float]]:
        """
        执行模板匹配
        
        Args:
            image: 搜索图像
            template: 模板图像
            threshold: 匹配阈值
            
        Returns:
            匹配结果 (x, y, score)，未找到返回 None
        """
        if self.enable_multi_scale:
            # 多尺度匹配
            best_result = None
            best_score = -1
            
            for scale in self.scale_factors:
                # 缩放模板
                scaled_template = cv2.resize(
                    template,
                    None,
                    fx=scale,
                    fy=scale,
                    interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC
                )
                
                # 如果缩放后的模板比搜索图像大，跳过
                if (scaled_template.shape[0] > image.shape[0] or
                    scaled_template.shape[1] > image.shape[1]):
                    continue
                
                # 执行匹配
                result = cv2.matchTemplate(image, scaled_template, cv2.TM_CCOEFF_NORMED)
                min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
                
                if max_val > best_score:
                    best_score = max_val
                    best_result = (max_loc[0], max_loc[1], max_val)
            
            if best_result and best_result[2] >= threshold:
                return best_result
            
            return None
        else:
            # 单尺度匹配
            result = cv2.matchTemplate(image, template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
            
            if max_val >= threshold:
                return (max_loc[0], max_loc[1], max_val)
            
            return None
    
    def find_packet(
        self,
        image: np.ndarray,
        region: Optional[Tuple[int, int, int, int]] = None
    ) -> Optional[Tuple[int, int]]:
        """
        在图像中查找红包图标
        
        Args:
            image: 目标图像
            region: 搜索区域，None 表示全图搜索
            
        Returns:
            红包中心坐标 (x, y)，未找到返回 None
        """
        return self.match_template(image, 'packet', region)
    
    def find_open_button(
        self,
        image: np.ndarray,
        region: Optional[Tuple[int, int, int, int]] = None
    ) -> Optional[Tuple[int, int]]:
        """
        在图像中查找"开"按钮
        
        Args:
            image: 目标图像
            region: 搜索区域，None 表示全图搜索
            
        Returns:
            按钮中心坐标 (x, y)，未找到返回 None
        """
        return self.match_template(image, 'open_button', region)
    
    def _increment_failure(self, template_type: str) -> None:
        """增加失败计数"""
        self._failure_count[template_type] = self._failure_count.get(template_type, 0) + 1
        
        # 检查是否超过失败阈值
        if self._failure_count[template_type] >= 3:
            self.logger.warning(
                f"{template_type} 图像识别连续失败 {self._failure_count[template_type]} 次，"
                "请检查模板图像或切换到坐标模式"
            )
    
    def _reset_failure(self, template_type: str) -> None:
        """重置失败计数"""
        self._failure_count[template_type] = 0
    
    def get_failure_count(self, template_type: str) -> int:
        """获取连续失败次数"""
        return self._failure_count.get(template_type, 0)
    
    def cache_screenshot(self, image: np.ndarray) -> None:
        """
        缓存截图
        
        Args:
            image: 截图图像
        """
        self._screenshot_cache.append(image)
        if len(self._screenshot_cache) > self.screenshot_cache_size:
            self._screenshot_cache.pop(0)
    
    def get_cached_screenshot(self, index: int = -1) -> Optional[np.ndarray]:
        """
        获取缓存的截图
        
        Args:
            index: 缓存索引，-1 表示最新的
            
        Returns:
            缓存的截图，不存在返回 None
        """
        if not self._screenshot_cache:
            return None
        
        if index == -1:
            return self._screenshot_cache[-1]
        
        if 0 <= index < len(self._screenshot_cache):
            return self._screenshot_cache[index]
        
        return None
    
    def clear_cache(self) -> None:
        """清空缓存"""
        self._screenshot_cache.clear()