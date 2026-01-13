"""
超快抢红包测试脚本（简化版本）
直接监控聊天窗口，检测到红包立即点击
"""

import sys
import time
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from red_packet_grabber.utils.logger import global_logger
from red_packet_grabber.utils.config_loader import ConfigLoader
from red_packet_grabber.utils.adb_helper import ADBHelper
from red_packet_grabber.core.fast_grab_engine import FastGrabEngine


def main():
    print("="*60)
    print("🚀 超快抢红包引擎（直接聊天窗口监控）")
    print("="*60)
    
    # 加载配置
    print("\n📝 加载配置...")
    config_loader = ConfigLoader('red_packet_grabber/config.yaml')
    config = config_loader.load()
    
    # 初始化日志
    logging_config = config_loader.get_logging_config()
    global_logger.setup(logging_config)
    
    # 连接设备
    print("📱 连接设备...")
    device_config = config_loader.get_device_config()
    device_id = device_config.get('device_id', '')
    
    if not device_id:
        print("❌ 错误：未配置device_id")
        return
    
    adb_helper = ADBHelper(device_id, device_config)
    
    if not adb_helper.connect():
        print(f"❌ 错误：无法连接到设备 {device_id}")
        return
    
    print(f"✅ 已连接到设备: {device_id}")
    
    # 创建引擎
    engine = FastGrabEngine(adb_helper, config)
    
    # 提示用户
    print("\n" + "="*60)
    print("⚠️  请确保：")
    print("   1. 已打开玩吧APP")
    print("   2. 已打开聊天界面")
    print("   3. 准备抢红包")
    print("="*60)
    print("\n💡 说明：")
    print("   - 程序将每50ms扫描一次聊天窗口")
    print("   - 检测到红包立即点击")
    print("   - 按 Ctrl+C 停止")
    print("="*60)
    
    input("\n按回车键开始监控...")
    
    # 启动引擎
    engine.start()
    
    try:
        print("\n🔍 正在监控聊天窗口，等待红包...")
        while True:
            time.sleep(1)
            
            # 每10秒输出一次统计
            if int(time.time()) % 10 == 0:
                stats = engine.get_statistics()
                print(f"  [统计] 扫描: {stats['scan_count']} | "
                      f"检测: {stats['detect_count']} | "
                      f"成功: {stats['total_grabbed']}")
    
    except KeyboardInterrupt:
        print("\n\n⏹️  停止监控")
    
    engine.stop()
    adb_helper.disconnect()
    
    print("\n👋 程序退出")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
