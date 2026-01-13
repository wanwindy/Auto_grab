"""
事件像素检测器测试脚本
用于测试事件驱动+快速像素分析系统的性能和准确性

测试项目：
1. ChatAreaMonitor - 聊天区域监控（目标：2-3ms）
2. FastPixelDetector - 快速像素检测（目标：15-25ms）
3. EventPixelDetector - 完整抢红包流程（目标：总延迟<200ms）
"""

import sys
import time
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from red_packet_grabber.utils.logger import global_logger
from red_packet_grabber.utils.config_loader import ConfigLoader
from red_packet_grabber.utils.adb_helper import ADBHelper
from red_packet_grabber.utils.chat_area_monitor import ChatAreaMonitor
from red_packet_grabber.utils.fast_pixel_detector import FastPixelDetector
from red_packet_grabber.core.event_pixel_detector import EventPixelDetector


def test_chat_monitor(adb_helper, config):
    """测试聊天区域监控器"""
    print("\n" + "="*60)
    print("测试 1: ChatAreaMonitor - 聊天区域监控")
    print("="*60)
    
    monitor = ChatAreaMonitor(config)
    
    print("📸 获取屏幕截图...")
    screenshot = adb_helper.screenshot_cv()
    
    if screenshot is None:
        print("❌ 获取截图失败")
        return
    
    # 性能测试：连续检测10次
    latencies = []
    for i in range(10):
        start = time.time()
        result = monitor.has_new_red_packet_message(screenshot)
        latency = (time.time() - start) * 1000
        latencies.append(latency)
        
        print(f"  检测 #{i+1}: {latency:.2f}ms, 结果: {'有新消息' if result else '无新消息'}")
    
    avg_latency = sum(latencies) / len(latencies)
    print(f"\n✅ 平均延迟: {avg_latency:.2f}ms")
    print(f"   目标延迟: 2-3ms")
    print(f"   状态: {'✅ 达标' if avg_latency <= 5 else '⚠️ 需优化'}")


def test_pixel_detector(adb_helper, config):
    """测试快速像素检测器"""
    print("\n" + "="*60)
    print("测试 2: FastPixelDetector - 快速像素检测")
    print("="*60)
    
    detector = FastPixelDetector(config)
    
    # 提示用户准备
    print("\n⚠️  请确保：")
    print("   1. 已打开玩吧APP")
    print("   2. 已进入聊天界面")
    print("   3. 聊天界面中有红包卡片")
    input("\n按回车键继续测试...")
    
    print("\n📸 获取聊天界面截图...")
    screenshot = adb_helper.screenshot_cv()
    
    if screenshot is None:
        print("❌ 获取截图失败")
        return
    
    # 性能测试
    print("\n🔍 开始像素检测...")
    start = time.time()
    position = detector.locate_red_packet(screenshot)
    latency = (time.time() - start) * 1000
    
    if position:
        print(f"✅ 成功定位红包: {position}")
        print(f"   延迟: {latency:.2f}ms")
        print(f"   目标延迟: 15-25ms")
        print(f"   状态: {'✅ 达标' if latency <= 30 else '⚠️ 需优化'}")
    else:
        print(f"❌ 未检测到红包（延迟: {latency:.2f}ms）")
        print("   可能原因：")
        print("   1. 聊天界面没有红包")
        print("   2. 红包颜色与预设不符")
        print("   3. ROI区域设置不正确")


def test_full_grabbing_flow(adb_helper, config):
    """测试完整抢红包流程"""
    print("\n" + "="*60)
    print("测试 3: EventPixelDetector - 完整抢红包流程")
    print("="*60)
    
    # 提示用户准备
    print("\n⚠️  请确保：")
    print("   1. 已打开玩吧APP")
    print("   2. 在游戏主界面（不是聊天界面）")
    print("   3. 准备发布红包或有人会发红包")
    input("\n按回车键开始监控（Ctrl+C停止）...")
    
    detector = EventPixelDetector(adb_helper, config)
    
    # 回调函数：记录结果
    results = []
    
    def on_grab_complete(event_info):
        results.append(event_info)
        success = event_info.get('success', False)
        latency = event_info.get('latency', 0)
        position = event_info.get('position')
        
        print(f"\n{'✅' if success else '❌'} 抢红包{'成功' if success else '失败'}")
        print(f"   位置: {position}")
        print(f"   总延迟: {latency:.2f}ms")
    
    # 启动检测器
    print("\n🚀 开始监控红包...")
    detector.start(callback=on_grab_complete)
    
    try:
        # 运行60秒或直到Ctrl+C
        for i in range(60):
            time.sleep(1)
            if i % 10 == 0:
                print(f"  监控中... ({i}/60秒)")
    except KeyboardInterrupt:
        print("\n\n⏹️  停止监控")
    
    detector.stop()
    
    # 输出统计
    if results:
        print("\n" + "="*60)
        print("📊 测试结果统计")
        print("="*60)
        
        success_count = sum(1 for r in results if r.get('success'))
        total_count = len(results)
        avg_latency = sum(r.get('latency', 0) for r in results) / total_count
        
        print(f"  检测次数: {total_count}")
        print(f"  成功次数: {success_count}")
        print(f"  成功率: {success_count/total_count:.1%}")
        print(f"  平均延迟: {avg_latency:.2f}ms")
        print(f"  目标成功率: 90%+")
        print(f"  目标延迟: <200ms")
    else:
        print("\n⚠️  未检测到任何红包事件")


def main():
    """主函数"""
    print("="*60)
    print("事件像素检测器测试工具")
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
        print("❌ 错误：config.yaml中未配置device_id")
        return
    
    adb_helper = ADBHelper(device_id, device_config)
    
    if not adb_helper.connect():
        print(f"❌ 错误：无法连接到设备 {device_id}")
        print("   请检查：")
        print("   1. 设备是否开启")
        print("   2. ADB调试是否开启")
        print("   3. device_id是否正确")
        return
    
    print(f"✅ 已连接到设备: {device_id}")
    
    # 测试菜单
    while True:
        print("\n" + "="*60)
        print("测试菜单")
        print("="*60)
        print("1. 测试聊天区域监控（ChatAreaMonitor）")
        print("2. 测试快速像素检测（FastPixelDetector）")
        print("3. 测试完整抢红包流程（EventPixelDetector）")
        print("4. 运行所有测试")
        print("0. 退出")
        print("="*60)
        
        choice = input("\n请选择测试项目 (0-4): ").strip()
        
        if choice == '1':
            test_chat_monitor(adb_helper, config)
        elif choice == '2':
            test_pixel_detector(adb_helper, config)
        elif choice == '3':
            test_full_grabbing_flow(adb_helper, config)
        elif choice == '4':
            test_chat_monitor(adb_helper, config)
            test_pixel_detector(adb_helper, config)
            test_full_grabbing_flow(adb_helper, config)
        elif choice == '0':
            print("\n👋 退出测试")
            break
        else:
            print("\n❌ 无效选择，请重试")
    
    # 清理
    adb_helper.disconnect()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
