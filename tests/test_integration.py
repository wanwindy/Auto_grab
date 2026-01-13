"""
集成测试：引擎启动和停止测试
"""
import pytest
import time
from red_packet_grabber.core.engine import Engine


class TestEngineIntegration:
    """引擎集成测试"""
    
    @pytest.fixture
    def engine_config_path(self):
        """引擎配置路径"""
        return 'red_packet_grabber/config.yaml'
    
    def test_engine_initialization(self, engine_config_path):
        """测试引擎初始化"""
        engine = Engine(engine_config_path)
        
        assert engine is not None
        assert engine.config is not None
        assert engine.logger is not None
    
    @pytest.mark.skip(reason="需要实际设备连接")
    def test_engine_start_without_device(self, engine_config_path):
        """测试无设备时启动引擎"""
        engine = Engine(engine_config_path)
        
        # 配置无效的设备ID
        engine.config['device']['device_id'] = 'invalid_device_12345'
        
        success = engine.start()
        
        # 应该失败
        assert success is False
    
    @pytest.mark.skip(reason="需要实际设备连接")
    def test_engine_start_with_device(self, engine_config_path):
        """测试有设备时启动引擎"""
        import os
        
        device_id = os.environ.get('TEST_DEVICE_ID')
        if not device_id:
            pytest.skip("需要配置TEST_DEVICE_ID环境变量")
        
        engine = Engine(engine_config_path)
        engine.config['device']['device_id'] = device_id
        
        success = engine.start()
        
        if success:
            # 测试引擎状态
            assert engine.is_running()
            
            # 等待一段时间
            time.sleep(2)
            
            # 停止引擎
            engine.stop()
            assert not engine.is_running()
        else:
            pytest.skip("设备连接失败")


class TestMonitorIntegration:
    """监测器集成测试"""
    
    def test_monitor_initialization(self):
        """测试监测器初始化"""
        from red_packet_grabber.core.monitor import Monitor
        from red_packet_grabber.core.notification_listener import NotificationListener
        from red_packet_grabber.core.screen_monitor import ScreenMonitor
        from red_packet_grabber.utils.adb_helper import ADBHelper
        from red_packet_grabber.utils.image_matcher import ImageMatcher
        from red_packet_grabber.utils.config_loader import ConfigLoader
        
        # 创建mock对象
        class MockADBHelper:
            def is_connected(self):
                return True
        
        class MockImageMatcher:
            pass
        
        loader = ConfigLoader('red_packet_grabber/config.yaml')
        config = loader.load()
        monitor_config = loader.get_monitor_config()
        
        notification_listener = NotificationListener(MockADBHelper(), monitor_config)
        screen_monitor = ScreenMonitor(MockADBHelper(), MockImageMatcher(), monitor_config)
        
        monitor = Monitor(notification_listener, screen_monitor, monitor_config)
        
        assert monitor is not None
        assert monitor.enable_notification is True
        assert monitor.enable_screen_scan is True
    
    def test_monitor_start_stop(self):
        """测试监测器启动和停止"""
        from red_packet_grabber.core.monitor import Monitor
        from red_packet_grabber.core.notification_listener import NotificationListener
        from red_packet_grabber.core.screen_monitor import ScreenMonitor
        from red_packet_grabber.utils.config_loader import ConfigLoader
        
        class MockADBHelper:
            def is_connected(self):
                return True
        
        class MockImageMatcher:
            pass
        
        loader = ConfigLoader('red_packet_grabber/config.yaml')
        config = loader.load()
        monitor_config = loader.get_monitor_config()
        
        notification_listener = NotificationListener(MockADBHelper(), monitor_config)
        screen_monitor = ScreenMonitor(MockADBHelper(), MockImageMatcher(), monitor_config)
        
        monitor = Monitor(notification_listener, screen_monitor, monitor_config)
        
        # 启动监测器
        success = monitor.start(lambda event: None)
        assert success is True
        assert monitor.is_running()
        
        # 等待一下
        time.sleep(1)
        
        # 停止监测器
        monitor.stop()
        assert not monitor.is_running()
    
    def test_monitor_statistics(self):
        """测试监测器统计"""
        from red_packet_grabber.core.monitor import Monitor
        from red_packet_grabber.core.notification_listener import NotificationListener
        from red_packet_grabber.core.screen_monitor import ScreenMonitor
        from red_packet_grabber.utils.config_loader import ConfigLoader
        
        class MockADBHelper:
            def is_connected(self):
                return True
        
        class MockImageMatcher:
            pass
        
        loader = ConfigLoader('red_packet_grabber/config.yaml')
        config = loader.load()
        monitor_config = loader.get_monitor_config()
        
        notification_listener = NotificationListener(MockADBHelper(), monitor_config)
        screen_monitor = ScreenMonitor(MockADBHelper(), MockImageMatcher(), monitor_config)
        
        monitor = Monitor(notification_listener, screen_monitor, monitor_config)
        
        # 启动监测器
        monitor.start(lambda event: None)
        time.sleep(0.5)
        
        # 获取统计信息
        stats = monitor.get_statistics()
        
        assert 'total_events' in stats
        assert 'notification_events' in stats
        assert 'screen_scan_events' in stats
        
        # 停止监测器
        monitor.stop()
