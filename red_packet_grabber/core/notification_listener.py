"""
通知监听器模块
使用 uiautomator2 实现无障碍服务通知监听，捕获玩吧APP的红包通知事件
"""

import time
import threading
from typing import Callable, Optional, Dict, Any
from ..utils.adb_helper import ADBHelper
from ..utils.logger import global_logger


class NotificationListener:
    """通知监听器"""
    
    def __init__(self, adb_helper: ADBHelper, config: Dict[str, Any]):
        """
        初始化通知监听器
        
        Args:
            adb_helper: ADB辅助工具实例
            config: 监测配置字典
        """
        self.adb_helper = adb_helper
        self.config = config
        self.logger = global_logger.get_logger()
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable] = None
        
        # 玩吧APP包名（从配置读取）
        self.target_package = config.get('package_name', 'com.wangba.wbclient')
        
        # 通知列表缓存
        self._seen_notifications = set()
        self._max_cache_size = 100
        
        # 监听间隔（秒）
        self.check_interval = config.get('check_interval', 0.5)
        
        # 性能优化：上次通知缓存时间
        self._last_cache_update = 0.0
        self._cached_notifications = []
        
    def start(self, callback: Callable) -> bool:
        """
        启动通知监听
        
        Args:
            callback: 红包事件回调函数，接收notification_info参数
            
        Returns:
            是否成功启动
        """
        if self._running:
            self.logger.warning("通知监听器已在运行")
            return False
        
        self._callback = callback
        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()
        
        self.logger.info("通知监听器已启动")
        return True
    
    def stop(self) -> None:
        """停止通知监听"""
        if not self._running:
            return
        
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        
        self.logger.info("通知监听器已停止")
    
    def _listen_loop(self) -> None:
        """监听循环"""
        self.logger.info("通知监听循环已开始")
        
        while self._running:
            try:
                # 检查设备连接
                if not self.adb_helper.is_connected():
                    self.logger.warning("设备未连接，等待重新连接...")
                    time.sleep(2.0)
                    continue
                
                # 获取通知列表
                notifications = self._get_notifications()
                
                # 检查新的红包通知
                for notification in notifications:
                    if self._is_red_packet_notification(notification):
                        notification_id = notification.get('key', '')
                        
                        # 如果是新通知
                        if notification_id not in self._seen_notifications:
                            self._seen_notifications.add(notification_id)
                            
                            # 限制缓存大小
                            if len(self._seen_notifications) > self._max_cache_size:
                                self._seen_notifications.clear()
                            
                            # 记录日志
                            self.logger.info(f"检测到红包通知: {notification.get('title', '')}")
                            
                            # 触发回调
                            if self._callback:
                                try:
                                    self._callback({
                                        'source': 'notification',
                                        'notification': notification,
                                        'timestamp': time.time()
                                    })
                                except Exception as e:
                                    self.logger.error(f"回调函数执行失败: {e}")
                
                # 等待下一次检查
                time.sleep(self.check_interval)
                
            except Exception as e:
                self.logger.error(f"通知监听循环发生错误: {e}")
                time.sleep(1.0)
    
    def _get_notifications(self) -> list:
        """
        获取当前通知列表
        
        Returns:
            通知列表
        """
        try:
            device = self.adb_helper._device
            if not device:
                return []
            
            # 性能优化：缓存通知数据（减少shell调用频率）
            current_time = time.time()
            if self._cached_notifications and (current_time - self._last_cache_update) < 1.0:
                return self._cached_notifications
            
            # 使用 uiautomator2 获取通知
            notifications = device.toast.get_message()
            
            # 如果 toast 没有内容，尝试其他方式
            if not notifications or notifications == '':
                # 通过 dumpsys notification 获取通知
                notification_data = self.adb_helper.shell("dumpsys notification")
                self._cached_notifications = self._parse_notifications(notification_data)
                self._last_cache_update = current_time
                return self._cached_notifications
            
            return []
            
        except Exception as e:
            self.logger.error(f"获取通知列表失败: {e}")
            return []
    
    def _parse_notifications(self, notification_data: str) -> list:
        """
        解析通知数据
        
        Args:
            notification_data: dumpsys notification 的输出
            
        Returns:
            解析后的通知列表
        """
        notifications = []
        
        try:
            lines = notification_data.split('\n')
            current_notification = {}
            
            for line in lines:
                line = line.strip()
                
                # 查找 notifications 列表
                if 'NotificationRecord' in line:
                    if current_notification:
                        notifications.append(current_notification)
                        current_notification = {}
                    continue
                
                # 解析标题
                if 'android.title=' in line:
                    title = line.split('android.title=')[1].split()[0].strip()
                    current_notification['title'] = title
                
                # 解析包名
                if 'pkg=' in line:
                    pkg = line.split('pkg=')[1].split()[0].strip()
                    current_notification['package'] = pkg
                
                # 解析通知ID
                if 'key=' in line:
                    key = line.split('key=')[1].split()[0].strip()
                    current_notification['key'] = key
            
            # 添加最后一个通知
            if current_notification:
                notifications.append(current_notification)
            
        except Exception as e:
            self.logger.error(f"解析通知数据失败: {e}")
        
        return notifications
    
    def _is_red_packet_notification(self, notification: Dict[str, Any]) -> bool:
        """
        判断是否为红包通知
        
        Args:
            notification: 通知字典
            
        Returns:
            是否为红包通知
        """
        # 检查包名是否为玩吧APP
        package = notification.get('package', '')
        if self.target_package not in package:
            return False
        
        # 检查标题是否包含红包相关关键词
        title = notification.get('title', '')
        red_packet_keywords = ['红包', 'red packet', 'hongbao']
        
        for keyword in red_packet_keywords:
            if keyword.lower() in title.lower():
                return True
        
        return False
    
    def clear_cache(self) -> None:
        """清空通知缓存"""
        self._seen_notifications.clear()
        self._cached_notifications = []
        self._last_cache_update = 0.0
        self.logger.debug("通知缓存已清空")
    
    def is_running(self) -> bool:
        """
        检查是否正在运行
        
        Returns:
            是否正在运行
        """
        return self._running
    
    def get_cache_size(self) -> int:
        """
        获取缓存大小
        
        Returns:
            缓存大小
        """
        return len(self._seen_notifications)
    
    def check_accessibility_permission(self) -> bool:
        """
        检查无障碍服务权限
        
        Returns:
            是否已授予权限
        """
        try:
            device = self.adb_helper._device
            if not device:
                return False
            
            # 检查 uiautomator2 服务是否可用
            info = device.info
            if info:
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"检查无障碍服务权限失败: {e}")
            return False
    
    def get_accessibility_permission_guide(self) -> str:
        """
        获取无障碍服务权限授予指南
        
        Returns:
            权限授予指南字符串
        """
        guide = """
====================================
无障碍服务权限授予指南
====================================

1. 打开手机设置
2. 进入"辅助功能"或"无障碍"菜单
3. 找到并进入"uiautomator2"或相关服务
4. 开启无障碍服务开关
5. 授予玩吧APP的通知权限

注意：
- 不同品牌的手机路径可能略有不同
- 如果找不到相关选项，请搜索"无障碍服务"
====================================
"""
        return guide