"""
单元测试：图像匹配器测试
"""
import pytest
import numpy as np
import cv2
from red_packet_grabber.utils.image_matcher import ImageMatcher


class TestImageMatcher:
    """图像匹配器测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.config = {
            'packet_template': 'tests/fixtures/packet_icon.png',
            'open_button_template': 'tests/fixtures/open_button.png',
            'match_threshold': 0.8,
            'open_button_threshold': 0.85,
            'enable_multi_scale': True,
            'scale_factors': [0.8, 1.0, 1.2],
            'performance': {
                'preload_images': False
            }
        }
        
    def test_init_image_matcher(self):
        """测试初始化图像匹配器"""
        matcher = ImageMatcher(self.config)
        assert matcher.match_threshold == 0.8
        assert matcher.open_button_threshold == 0.85
        assert matcher.enable_multi_scale is True
    
    def test_match_template_no_template(self, tmp_path):
        """测试模板文件不存在的情况"""
        config = self.config.copy()
        config['packet_template'] = 'non_existent.png'
        
        matcher = ImageMatcher(config)
        result = matcher.find_packet(np.zeros((100, 100, 3), dtype=np.uint8))
        
        assert result is None
    
    def test_match_template_small_search_region(self, tmp_path):
        """测试搜索区域小于模板的情况"""
        # 创建一个小的模板
        template = np.ones((100, 100, 3), dtype=np.uint8)
        template_path = tmp_path / 'template.png'
        cv2.imwrite(str(template_path), template)
        
        # 创建一个更小的搜索图像
        search_image = np.ones((50, 50, 3), dtype=np.uint8)
        
        config = self.config.copy()
        config['packet_template'] = str(template_path)
        
        matcher = ImageMatcher(config)
        result = matcher.find_packet(search_image)
        
        assert result is None
    
    def test_multi_scale_disabled(self):
        """测试禁用多尺度匹配"""
        config = self.config.copy()
        config['enable_multi_scale'] = False
        
        matcher = ImageMatcher(config)
        assert matcher.enable_multi_scale is False
    
    def test_failure_counting(self, tmp_path):
        """测试失败计数"""
        template = np.ones((50, 50, 3), dtype=np.uint8)
        template_path = tmp_path / 'template.png'
        cv2.imwrite(str(template_path), template)
        
        config = self.config.copy()
        config['packet_template'] = str(template_path)
        config['open_button_template'] = str(template_path)
        
        matcher = ImageMatcher(config)
        
        # 进行多次失败的匹配
        search_image = np.random.randint(0, 255, (200, 200, 3), dtype=np.uint8)
        for _ in range(5):
            matcher.find_packet(search_image)
        
        # 检查失败计数
        packet_failures = matcher.get_failure_count('packet')
        assert packet_failures >= 3  # 应该触发警告
    
    def test_cache_management(self, tmp_path):
        """测试截图缓存管理"""
        template = np.ones((50, 50, 3), dtype=np.uint8)
        template_path = tmp_path / 'template.png'
        cv2.imwrite(str(template_path), template)
        
        config = self.config.copy()
        config['packet_template'] = str(template_path)
        config['performance'] = {
            'screenshot_cache_size': 3
        }
        
        matcher = ImageMatcher(config)
        
        # 添加多个缓存
        for i in range(5):
            screenshot = np.random.randint(0, 255, (200, 200, 3), dtype=np.uint8)
            matcher.cache_screenshot(screenshot)
        
        # 缓存应该只保留最后3个
        assert len(matcher._screenshot_cache) == 3
        
        # 测试获取缓存
        latest = matcher.get_cached_screenshot(-1)
        assert latest is not None
        
        # 测试清空缓存
        matcher.clear_cache()
        assert len(matcher._screenshot_cache) == 0
