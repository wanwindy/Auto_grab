"""
超快红包抢夺引擎（简化版本）
直接监控聊天窗口，检测到红包立即点击

特点：
- 高频扫描（50ms间隔）
- 直接检测+点击（一步到位）
- 极简流程，最快速度
"""

import time
import threading
from typing import Optional
from ..utils.adb_helper import ADBHelper
from .direct_chat_monitor import UltraFastChatMonitor
from ..utils.logger import global_logger


class FastGrabEngine:
    """超快红包抢夺引擎"""
    
    def __init__(self, adb_helper: ADBHelper, config: dict):
        """
        初始化引擎
        
        Args:
            adb_helper: ADB辅助工具
            config: 配置字典
        """
        self.adb_helper = adb_helper
        self.config = config
        self.logger = global_logger.get_logger()
        
        # 超极速聊天窗口监控器
        self.monitor = UltraFastChatMonitor(adb_helper, config)
        
        # 运行状态
        self._running = False
        self._thread: Optional[threading.Thread] = None
        
        # 统计
        self._total_grabbed = 0
        self._start_time = 0.0
    
    def start(self) -> bool:
        """启动引擎"""
        if self._running:
            self.logger.warning("引擎已在运行")
            return False
        
        self._running = True
        self._start_time = time.time()
        
        # 创建监控线程
        self._thread = threading.Thread(target=self._grab_loop, daemon=True)
        self._thread.start()
        
        self.logger.info("🚀 超快抢红包引擎已启动！")
        return True
    
    def stop(self) -> None:
        """停止引擎"""
        if not self._running:
            return
        
        self._running = False
        
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        
        elapsed = time.time() - self._start_time
        stats = self.monitor.get_statistics()
        
        self.logger.info(
            f"引擎已停止 | "
            f"运行时间: {elapsed:.1f}s | "
            f"扫描次数: {stats['scan_count']} | "
            f"检测到红包: {stats['detect_count']} | "
            f"成功率: {stats['detect_rate']:.1%}"
        )
    
    def _grab_loop(self) -> None:
        """抢红包循环"""
        self.logger.info("开始监控聊天窗口...")
        
        scan_interval = self.config.get('direct_chat_monitor', {}).get('scan_interval', 0.05)
        
        while self._running:
            try:
                # 检查设备连接
                if not self.adb_helper.is_connected():
                    self.logger.warning("设备断开，等待重连...")
                    time.sleep(2.0)
                    continue
                
                # 检测并点击红包
                if self.monitor.detect_and_click():
                    self._total_grabbed += 1
                    self.logger.info(f"✅ 成功抢到红包！总计: {self._total_grabbed}")
                    
                    # 短暂休息，避免重复点击
                    time.sleep(0.3)
                
                # 休息一下再继续扫描
                time.sleep(scan_interval)
                
            except Exception as e:
                self.logger.error(f"抢红包循环错误: {e}")
                time.sleep(1.0)
    
    def is_running(self) -> bool:
        """检查是否运行中"""
        return self._running
    
    def get_statistics(self) -> dict:
        """获取统计信息"""
        monitor_stats = self.monitor.get_statistics()
        return {
            'total_grabbed': self._total_grabbed,
            'uptime_seconds': time.time() - self._start_time if self._start_time > 0 else 0,
            **monitor_stats
        }
