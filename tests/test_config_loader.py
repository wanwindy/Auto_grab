"""
单元测试：配置加载器测试
"""
import pytest
import yaml
from pathlib import Path
from red_packet_grabber.utils.config_loader import ConfigLoader


class TestConfigLoader:
    """配置加载器测试"""
    
    def test_load_config_success(self):
        """测试成功加载配置"""
        loader = ConfigLoader('red_packet_grabber/config.yaml')
        config = loader.load()
        
        assert config is not None
        assert 'device' in config
        assert 'monitor' in config
        assert 'image' in config
    
    def test_get_config_sections(self):
        """测试获取配置各部分"""
        loader = ConfigLoader('red_packet_grabber/config.yaml')
        config = loader.load()
        
        device_config = loader.get_device_config()
        assert 'device_id' in device_config
        
        monitor_config = loader.get_monitor_config()
        assert 'enable_notification' in monitor_config
        
        image_config = loader.get_image_config()
        assert 'match_threshold' in image_config
    
    def test_config_validation_valid(self):
        """测试有效配置验证"""
        loader = ConfigLoader('red_packet_grabber/config.yaml')
        loader.load()
        # 如果配置无效，会在load()时抛出异常
        
        assert True  # 如果没有异常，测试通过
    
    def test_config_validation_invalid_threshold(self, tmp_path):
        """测试无效的匹配阈值"""
        # 创建临时配置文件
        config_path = tmp_path / "test_config.yaml"
        config_data = {
            'image': {
                'match_threshold': 1.5  # 无效值，应该 <= 1.0
            }
        }
        
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config_data, f)
        
        loader = ConfigLoader(str(config_path))
        
        with pytest.raises(ValueError):
            loader.load()
    
    def test_config_validation_invalid_scan_interval(self, tmp_path):
        """测试无效的扫描间隔"""
        config_path = tmp_path / "test_config.yaml"
        config_data = {
            'monitor': {
                'scan_interval': 20.0  # 无效值，应该 <= 10.0
            }
        }
        
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config_data, f)
        
        loader = ConfigLoader(str(config_path))
        
        with pytest.raises(ValueError):
            loader.load()
