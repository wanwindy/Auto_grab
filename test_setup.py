"""
测试环境设置
"""
import cv2
import sys

def test_environment():
    """测试环境配置"""
    
    print("=" * 60)
    print("环境测试")
    print("=" * 60)
    
    # 测试OpenCV
    print("\n[1/3] 测试OpenCV...")
    try:
        print(f"OpenCV版本: {cv2.__version__}")
        print("✅ OpenCV正常")
    except Exception as e:
        print(f"❌ OpenCV错误: {e}")
        return False
    
    # 测试图像读取
    print("\n[2/3] 测试图像读取...")
    try:
        img = cv2.imread('test_screenshot.png')
        if img is None:
            print("❌ 无法读取图像")
            print("   请确认test_screenshot.png文件存在且格式正确")
            print("   可以运行 fix_issues.bat 来生成测试图像")
            return False
        print(f"✅ 图像读取成功")
        print(f"   尺寸: {img.shape}")
        print(f"   数据类型: {img.dtype}")
    except Exception as e:
        print(f"❌ 错误: {e}")
        return False
    
    # 测试图像匹配
    print("\n[3/3] 测试图像匹配...")
    try:
        import numpy as np
        # 创建简单的测试模板
        template = img[0:100, 0:100]  # 截取左上角100x100区域
        
        # 测试模板匹配
        result = cv2.matchTemplate(img, template, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
        
        print(f"✅ 图像匹配测试成功")
        print(f"   最大匹配值: {max_val:.4f}")
    except Exception as e:
        print(f"❌ 错误: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("✅ 所有测试通过！")
    print("=" * 60)
    return True

if __name__ == '__main__':
    success = test_environment()
    sys.exit(0 if success else 1)
