"""
颜色调试工具
用于分析聊天窗口中的颜色分布，找到正确的红包颜色HSV阈值
"""

import sys
import cv2
import numpy as np
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from red_packet_grabber.utils.logger import global_logger
from red_packet_grabber.utils.config_loader import ConfigLoader
from red_packet_grabber.utils.adb_helper import ADBHelper


def analyze_colors():
    """分析聊天窗口颜色分布"""
    print("="*60)
    print("🎨 红包颜色分析工具")
    print("="*60)
    
    # 加载配置
    config_loader = ConfigLoader('red_packet_grabber/config.yaml')
    config = config_loader.load()
    
    # 初始化日志
    logging_config = config_loader.get_logging_config()
    global_logger.setup(logging_config)
    
    # 连接设备
    print("\n📱 连接设备...")
    device_config = config_loader.get_device_config()
    device_id = device_config.get('device_id', '')
    
    adb_helper = ADBHelper(device_id, device_config)
    
    if not adb_helper.connect():
        print(f"❌ 无法连接到设备")
        return
    
    print(f"✅ 已连接: {device_id}")
    
    # 获取ROI配置
    roi_config = config.get('direct_chat_monitor', {}).get('chat_window_roi', {})
    x1 = roi_config.get('x_min', 30)
    y1 = roi_config.get('y_min', 500)
    x2 = roi_config.get('x_max', 650)
    y2 = roi_config.get('y_max', 1850)
    
    print(f"\n📐 ROI范围: ({x1},{y1}) - ({x2},{y2})")
    print("\n⚠️  请确保聊天界面显示红包，然后按回车...")
    input()
    
    # 截图
    print("\n📸 正在截图...")
    screenshot = adb_helper.screenshot_cv()
    
    if screenshot is None:
        print("❌ 截图失败")
        return
    
    # 提取ROI
    roi = screenshot[y1:y2, x1:x2]
    
    # 转换到HSV
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    
    print("\n🔍 分析颜色分布...")
    
    # 分析不同颜色范围的像素数
    color_ranges = [
        ("玫红色1 (H:160-175)", np.array([160, 100, 150]), np.array([175, 255, 255])),
        ("玫红色2 (H:155-180)", np.array([155, 80, 120]), np.array([180, 255, 255])),
        ("粉红色 (H:150-170)", np.array([150, 50, 150]), np.array([170, 255, 255])),
        ("红色 (H:0-10)", np.array([0, 100, 150]), np.array([10, 255, 255])),
        ("深红色 (H:170-180)", np.array([170, 100, 150]), np.array([180, 255, 255])),
        ("金色 (H:20-35)", np.array([20, 180, 200]), np.array([35, 255, 255])),
        ("橙色 (H:10-25)", np.array([10, 100, 150]), np.array([25, 255, 255])),
    ]
    
    print("\n" + "="*60)
    print("颜色分析结果：")
    print("="*60)
    
    for name, lower, upper in color_ranges:
        mask = cv2.inRange(hsv, lower, upper)
        pixel_count = np.sum(mask > 0)
        percentage = (pixel_count / (roi.shape[0] * roi.shape[1])) * 100
        
        print(f"{name:30s}: {pixel_count:7d} 像素 ({percentage:5.2f}%)")
    
    # 保存图像以供检查
    print("\n💾 正在保存图像...")
    
    # 保存原图ROI
    cv2.imwrite("debug_roi.png", roi)
    print("  - debug_roi.png（原始聊天窗口）")
    
    # 保存不同颜色mask
    for name, lower, upper in color_ranges[:5]:  # 只保存前几个
        mask = cv2.inRange(hsv, lower, upper)
        filename = f"debug_{name.split()[0]}.png"
        cv2.imwrite(filename, mask)
        print(f"  - {filename}")
    
    print("\n" + "="*60)
    print("💡 建议：")
    print("1. 查看像素数最多的颜色范围")
    print("2. 打开debug_*.png查看哪个mask正确覆盖红包")
    print("3. 根据结果调整config.yaml中的HSV阈值")
    print("="*60)


if __name__ == "__main__":
    try:
        analyze_colors()
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
