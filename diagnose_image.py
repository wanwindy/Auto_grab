import cv2
import numpy as np
import os

def diagnose():
    # 图像路径
    image_path = r"C:/Users/Administrator/.gemini/antigravity/brain/09a099c0-b8f7-431a-954c-44dd2fdc6d4b/uploaded_image_1768242941339.png"
    
    if not os.path.exists(image_path):
        print(f"❌ 错误：找不到文件 {image_path}")
        return

    print(f"Loading image: {image_path}")
    img = cv2.imread(image_path)
    if img is None:
        print("❌ 无法读取图片")
        return

    # ROI 配置 (来自 direct_chat_monitor.py)
    x1, y1 = 30, 500
    x2, y2 = 650, 1850
    
    print(f"Original shape: {img.shape}")
    
    # 提取 ROI
    # 注意：如果图片尺寸小于 ROI，需要调整
    h, w = img.shape[:2]
    if h < y2 or w < x2:
        print(f"⚠️ 图片尺寸 ({w}x{h}) 小于 ROI，将使用全图")
        roi = img
    else:
        roi = img[y1:y2, x1:x2]
        print(f"ROI shape: {roi.shape}")

    # 下采样
    downsample = 0.25
    small = cv2.resize(roi, None, fx=downsample, fy=downsample, interpolation=cv2.INTER_LINEAR)
    print(f"Small shape: {small.shape}")

    # 转换 HSV
    small_hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)

    # 当前阈值
    gold_lower = np.array([15, 150, 180], dtype=np.uint8)
    gold_upper = np.array([40, 255, 255], dtype=np.uint8)

    # 检测
    mask = cv2.inRange(small_hsv, gold_lower, gold_upper)
    gold_pixels = np.sum(mask > 0)
    print(f"Gold pixels found: {gold_pixels}")

    # 查找轮廓
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    print(f"Contours found: {len(contours)}")

    # 分析每个轮廓
    print("\n--- Contours Analysis ---")
    for i, cnt in enumerate(contours):
        area = cv2.contourArea(cnt)
        if area < 5: continue # 忽略太小的噪点
        
        perimeter = cv2.arcLength(cnt, True)
        circularity = 0
        if perimeter > 0:
            circularity = 4 * np.pi * area / (perimeter * perimeter)
            
        # 计算平均颜色
        mask_cnt = np.zeros(mask.shape, dtype=np.uint8)
        cv2.drawContours(mask_cnt, [cnt], -1, 255, -1)
        mean_val = cv2.mean(small_hsv, mask=mask_cnt)
        
        print(f"Contour #{i}:")
        print(f"  Area: {area:.2f} (Original scale approx: {area * (1/downsample)**2:.2f})")
        print(f"  Circularity: {circularity:.4f}")
        print(f"  Mean HSV: H={mean_val[0]:.1f}, S={mean_val[1]:.1f}, V={mean_val[2]:.1f}")
        
        # 绘制轮廓
        cv2.drawContours(small, [cnt], -1, (0, 255, 0), 1)

    # 保存结果图
    output_path = "diagnose_result.jpg"
    cv2.imwrite(output_path, small)
    
    # Write log to file
    with open("diagnose_log.txt", "w", encoding="utf-8") as f:
        f.write(f"Loading image: {image_path}\n")
        f.write(f"Original shape: {img.shape}\n")
        if h < y2 or w < x2:
            f.write(f"⚠️ 图片尺寸 ({w}x{h}) 小于 ROI，将使用全图\n")
        else:
            f.write(f"ROI shape: {roi.shape}\n")
        f.write(f"Small shape: {small.shape}\n")
        f.write(f"Gold pixels found: {gold_pixels}\n")
        f.write(f"Contours found: {len(contours)}\n")
        f.write("\n--- Contours Analysis ---\n")
        for i, cnt in enumerate(contours):
            area = cv2.contourArea(cnt)
            if area < 5: continue
            perimeter = cv2.arcLength(cnt, True)
            circularity = 0
            if perimeter > 0:
                circularity = 4 * np.pi * area / (perimeter * perimeter)
            mask_cnt = np.zeros(mask.shape, dtype=np.uint8)
            cv2.drawContours(mask_cnt, [cnt], -1, 255, -1)
            mean_val = cv2.mean(small_hsv, mask=mask_cnt)
            f.write(f"Contour #{i}:\n")
            f.write(f"  Area: {area:.2f} (Original scale approx: {area * (1/downsample)**2:.2f})\n")
            f.write(f"  Circularity: {circularity:.4f}\n")
            f.write(f"  Mean HSV: H={mean_val[0]:.1f}, S={mean_val[1]:.1f}, V={mean_val[2]:.1f}\n")
            
    print(f"\nSaved result to {output_path} and log to diagnose_log.txt")

if __name__ == "__main__":
    diagnose()
