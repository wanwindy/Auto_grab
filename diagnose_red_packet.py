"""
红包检测诊断脚本
帮助分析为什么无法检测到红包

功能：
1. 截取当前屏幕
2. 可视化ROI区域
3. 分析金色像素分布
4. 显示HSV值范围
5. 生成诊断报告
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import cv2
import numpy as np
from red_packet_grabber.utils.config_loader import ConfigLoader
from red_packet_grabber.utils.adb_helper import ADBHelper


def main():
    print("=" * 80)
    print("🔍 红包检测诊断工具")
    print("=" * 80)
    
    # 加载配置
    print("\n📝 加载配置...")
    config_loader = ConfigLoader('red_packet_grabber/config.yaml')
    config = config_loader.load()
    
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
    
    # 获取ROI配置
    roi_config = config.get('direct_chat_monitor', {}).get('chat_window_roi', {})
    x1 = roi_config.get('x_min', 50)
    y1 = roi_config.get('y_min', 600)
    x2 = roi_config.get('x_max', 630)
    y2 = roi_config.get('y_max', 1800)
    
    print(f"\n🎯 ROI区域: ({x1}, {y1}) -> ({x2}, {y2})")
    print(f"   宽度: {x2-x1}px, 高度: {y2-y1}px")
    
    # 截取屏幕
    print("\n📸 截取屏幕...")
    screenshot = adb_helper.screenshot_cv()
    
    if screenshot is None:
        print("❌ 截图失败")
        return
    
    print(f"✅ 截图成功！尺寸: {screenshot.shape[1]}x{screenshot.shape[0]}")
    
    # 保存原始截图
    cv2.imwrite("diagnose_full_screenshot.png", screenshot)
    print("💾 已保存: diagnose_full_screenshot.png")
    
    # 提取ROI区域
    roi = screenshot[y1:y2, x1:x2].copy()
    cv2.imwrite("diagnose_roi.png", roi)
    print("💾 已保存: diagnose_roi.png")
    
    # 转换到HSV
    roi_hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    
    # 金色按钮阈值（当前配置）
    gold_lower = np.array([15, 150, 180], dtype=np.uint8)
    gold_upper = np.array([40, 255, 255], dtype=np.uint8)
    
    print(f"\n🎨 金色HSV阈值:")
    print(f"   下限: H={gold_lower[0]}, S={gold_lower[1]}, V={gold_lower[2]}")
    print(f"   上限: H={gold_upper[0]}, S={gold_upper[1]}, V={gold_upper[2]}")
    
    # 检测金色区域
    gold_mask = cv2.inRange(roi_hsv, gold_lower, gold_upper)
    gold_pixels = np.sum(gold_mask > 0)
    total_pixels = roi.shape[0] * roi.shape[1]
    gold_ratio = gold_pixels / total_pixels * 100
    
    print(f"\n📊 金色像素分析:")
    print(f"   检测到的金色像素: {gold_pixels}")
    print(f"   总像素数: {total_pixels}")
    print(f"   占比: {gold_ratio:.2f}%")
    
    # 保存金色mask
    cv2.imwrite("diagnose_gold_mask.png", gold_mask)
    print("💾 已保存: diagnose_gold_mask.png")
    
    # 可视化检测结果
    visualization = roi.copy()
    
    # 绘制金色区域
    gold_vis = cv2.bitwise_and(roi, roi, mask=gold_mask)
    cv2.imwrite("diagnose_gold_detected.png", gold_vis)
    print("💾 已保存: diagnose_gold_detected.png")
    
    # 查找contours
    contours, _ = cv2.findContours(gold_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    print(f"\n🔍 找到 {len(contours)} 个金色轮廓")
    
    if contours:
        # 分析每个轮廓
        valid_buttons = []
        for i, contour in enumerate(contours):
            area = cv2.contourArea(contour)
            perimeter = cv2.arcLength(contour, True)
            
            if perimeter > 0:
                circularity = 4 * np.pi * area / (perimeter * perimeter)
            else:
                circularity = 0
            
            print(f"\n   轮廓 #{i+1}:")
            print(f"      面积: {area:.1f}px²")
            print(f"      周长: {perimeter:.1f}px")
            print(f"      圆形度: {circularity:.3f}")
            
            # 判断是否符合按钮特征
            min_area = 30
            max_area = 600
            min_circ = 0.35
            
            is_valid = (min_area <= area <= max_area) and (circularity >= min_circ)
            
            if is_valid:
                print(f"      ✅ 符合按钮特征")
                valid_buttons.append(contour)
                # 绘制绿色轮廓
                cv2.drawContours(visualization, [contour], -1, (0, 255, 0), 2)
            else:
                print(f"      ❌ 不符合按钮特征")
                reasons = []
                if area < min_area:
                    reasons.append(f"面积太小(< {min_area})")
                if area > max_area:
                    reasons.append(f"面积太大(> {max_area})")
                if circularity < min_circ:
                    reasons.append(f"圆形度不足(< {min_circ})")
                print(f"         原因: {', '.join(reasons)}")
                # 绘制红色轮廓
                cv2.drawContours(visualization, [contour], -1, (0, 0, 255), 2)
        
        # 保存可视化结果
        cv2.imwrite("diagnose_visualization.png", visualization)
        print(f"\n💾 已保存: diagnose_visualization.png")
        print(f"   (绿色=有效按钮, 红色=被过滤)")
        
        print(f"\n✨ 检测结果:")
        print(f"   有效按钮数量: {len(valid_buttons)}")
        
        if not valid_buttons:
            print("\n⚠️  未检测到有效的红包按钮！")
            print("\n可能的原因：")
            print("   1. ROI区域设置不正确（未包含红包）")
            print("   2. 金色HSV阈值不匹配实际颜色")
            print("   3. 按钮面积/圆形度阈值过严")
            print("   4. 当前屏幕中没有红包")
            
            print("\n🔧 建议的调试步骤：")
            print("   1. 查看 diagnose_roi.png 确认ROI区域是否包含聊天窗口")
            print("   2. 查看 diagnose_gold_mask.png 看金色检测是否准确")
            print("   3. 查看 diagnose_visualization.png 看轮廓检测结果")
            print("   4. 如果金色检测不准确，需要调整HSV阈值")
            print("   5. 如果轮廓被过滤，需要调整面积/圆形度阈值")
        else:
            print(f"   ✅ 成功检测到 {len(valid_buttons)} 个有效按钮！")
    else:
        print("\n❌ 未检测到任何金色区域")
        print("\n🔧 建议：")
        print("   1. 检查是否有红包在聊天窗口中")
        print("   2. 查看 diagnose_gold_mask.png 看金色是否被检测到")
        print("   3. 如果完全没有金色，说明HSV阈值不匹配")
        print("   4. 尝试调整gold_lower和gold_upper的HSV范围")
    
    # 采样分析ROI中的颜色分布
    print("\n🎨 ROI颜色分布采样（取10个点）:")
    h, w = roi.shape[:2]
    sample_points = [
        (w//4, h//4), (w//2, h//4), (3*w//4, h//4),
        (w//4, h//2), (w//2, h//2), (3*w//4, h//2),
        (w//4, 3*h//4), (w//2, 3*h//4), (3*w//4, 3*h//4),
        (w//2, h//6)
    ]
    
    for i, (px, py) in enumerate(sample_points, 1):
        bgr = roi[py, px]
        hsv = roi_hsv[py, px]
        print(f"   点{i} ({px},{py}): BGR=({bgr[0]},{bgr[1]},{bgr[2]}) "
              f"HSV=({hsv[0]},{hsv[1]},{hsv[2]})")
    
    print("\n" + "=" * 80)
    print("✅ 诊断完成！请查看生成的图片文件进行分析。")
    print("=" * 80)
    
    adb_helper.disconnect()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
