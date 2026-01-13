# 解决ADB调试和图像问题

## 🐛 问题1：adb调试未显示端口号

### 解决方案

#### 步骤1：确认ADB调试已开启

```
1. 在雷电模拟器中，点击右上角"设置"按钮（⚙️图标）
2. 进入"其他设置"
3. 找到"ADB调试"选项
4. 开启"ADB调试"开关

⚠️ 重要：开启后端口应该是 5555
```

#### 步骤2：如果没看到端口号，尝试以下方法

**方法1：查看属性**
```
1. 在模拟器中进入"设置"
2. 点击"关于平板电脑"
3. 连续点击"版本号"7次，开启开发者模式
4. 返回设置，找到"开发者选项"
5. 在这里可以看到ADB端口信息
```

**方法2：重启模拟器**
```
1. 完全关闭模拟器（右键任务栏图标 → 退出）
2. 重新启动模拟器
3. 重新进入设置 → 其他设置 → ADB调试
4. 现在应该能看到端口号
```

**方法3：使用默认端口**
```
如果仍然看不到端口号，雷电模拟器的默认端口是：5555

直接使用这个端口连接即可。
```

#### 步骤3：验证连接

```bash
# 1. 打开命令提示符（Win + R → 输入cmd → 回车）

# 2. 连接模拟器（使用默认端口5555）
adb connect 127.0.0.1:5555

# 3. 查看已连接设备
adb devices

# 应该看到：
# List of devices attached
# 127.0.0.1:5555    device

# 或者：
# emulator-5554   device
```

---

## 🐛 问题2：图像读取错误

### 错误信息
```
ERROR: Cannot read "image.png" (this model does not support image input)
```

### 原因分析

这个错误通常是因为：
1. image.png 文件不存在
2. 图像文件格式不正确
3. OpenCV版本问题

### 解决方案

#### 方法1：重新截图（推荐）

```bash
# 1. 使用ADB重新截图
adb -s 127.0.0.1:5555 shell screencap -p > screenshot.png

# 2. 检查文件是否生成成功
dir screenshot.png

# 3. 查看文件大小（应该大于100KB）
```

#### 方法2：检查图像文件

```bash
# 1. 查看文件是否存在
dir image.png

# 2. 如果不存在，重新截图
adb -s 127.0.0.1:5555 shell screencap -p > image.png

# 3. 验证文件
dir image.png
```

#### 方法3：使用Python测试图像读取

创建测试文件 `test_image.py`：

```python
import cv2
import sys

try:
    # 读取图像
    img = cv2.imread('image.png')
    
    if img is None:
        print("❌ 无法读取图像文件")
        print("可能原因：")
        print("1. 文件不存在")
        print("2. 文件格式不支持")
        print("3. 文件已损坏")
        sys.exit(1)
    
    print(f"✅ 图像读取成功")
    print(f"   图像尺寸: {img.shape}")
    print(f"   数据类型: {img.dtype}")
    
except Exception as e:
    print(f"❌ 错误: {e}")
    sys.exit(1)
```

运行测试：
```bash
python test_image.py
```

#### 方法4：重新转换图像格式

如果图像文件有问题，重新转换：

```bash
# 1. 先删除旧文件
del image.png

# 2. 重新截图
adb -s 127.0.0.1:5555 shell screencap -p > image.png

# 3. 验证文件
python -c "import cv2; img = cv2.imread('image.png'); print('✅ 成功' if img is not None else '❌ 失败')"
```

---

## 🚀 完整测试流程

### 1. 验证ADB连接

```bash
# 1.1 重启ADB服务
adb kill-server
adb start-server

# 1.2 连接模拟器（使用127.0.0.1:5555）
adb connect 127.0.0.1:5555

# 1.3 查看设备
adb devices

# 应该看到设备已连接
```

### 2. 截图测试

```bash
# 2.1 截图并保存
adb -s 127.0.0.1:5555 shell screencap -p > test_screenshot.png

# 2.2 查看文件
dir test_screenshot.png

# 2.3 文件大小应该 > 100KB
```

### 3. Python测试

创建 `test_setup.py`:

```python
import cv2
import sys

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
    sys.exit(1)

# 测试图像读取
print("\n[2/3] 测试图像读取...")
try:
    img = cv2.imread('test_screenshot.png')
    if img is None:
        print("❌ 无法读取图像")
        print("   请确认test_screenshot.png文件存在且格式正确")
        sys.exit(1)
    print(f"✅ 图像读取成功")
    print(f"   尺寸: {img.shape}")
except Exception as e:
    print(f"❌ 错误: {e}")
    sys.exit(1)

# 测试图像匹配
print("\n[3/3] 测试图像匹配...")
try:
    # 创建简单的测试模板
    import numpy as np
    template = img[0:100, 0:100]  # 截取左上角100x100区域
    
    # 测试模板匹配
    result = cv2.matchTemplate(img, template, cv2.TM_CCOEFF_NORMED)
    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
    
    print(f"✅ 图像匹配测试成功")
    print(f"   最大匹配值: {max_val:.4f}")
except Exception as e:
    print(f"❌ 错误: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("所有测试通过！")
print("=" * 60)
```

运行测试：
```bash
# 先截图
adb -s 127.0.0.1:5555 shell screencap -p > test_screenshot.png

# 运行测试
python test_setup.py
```

---

## 🔧 快速修复脚本

创建 `fix_issues.bat`:

```batch
@echo off
echo ========================================
echo 快速修复ADB和图像问题
echo ========================================
echo.

REM 1. 重启ADB
echo [1/4] 重启ADB服务...
adb kill-server
adb start-server
echo ✅ ADB服务已重启
echo.

REM 2. 连接模拟器
echo [2/4] 连接模拟器...
adb connect 127.0.0.1:5555
echo ✅ 已尝试连接 127.0.0.1:5555
echo.

REM 3. 查看设备
echo [3/4] 查看已连接设备...
echo ========================================
adb devices
echo ========================================
echo.

REM 4. 重新截图
echo [4/4] 重新截图...
adb -s 127.0.0.1:5555 shell screencap -p > test_screenshot.png
echo ✅ 截图已保存到 test_screenshot.png
echo.

REM 5. 测试图像
echo 测试图像读取...
python -c "import cv2; img = cv2.imread('test_screenshot.png'); print('✅ 图像读取成功' if img is not None else '❌ 图像读取失败')"

echo.
echo ========================================
echo 修复完成！
echo ========================================
pause
```

运行修复脚本：
```bash
# Windows用户
fix_issues.bat
```

---

## 📋 完整配置检查清单

### ADB连接检查
- [ ] 模拟器已启动
- [ ] ADB调试已开启（设置 → 其他设置 → ADB调试）
- [ ] 端口号为 5555（如果未显示，使用默认）
- [ ] adb connect 127.0.0.1:5555 成功
- [ ] adb devices 能看到设备

### 图像文件检查
- [ ] 删除旧的 image.png（如果有）
- [ ] 重新截图：adb shell screencap -p > image.png
- [ ] 文件大小 > 100KB
- [ ] Python能成功读取图像
- [ ] cv2.imread('image.png') 返回有效图像

### 项目配置检查
- [ ] config.yaml 中 device_id 已设置
- [ ] 设备ID为 "127.0.0.1:5555" 或 "emulator-5554"
- [ ] templates/packet_icon.png 已准备
- [ ] templates/open_button.png 已准备

---

## 🎯 下一步操作

### 1. 立即执行

```bash
# 运行修复脚本
fix_issues.bat

# 或手动执行
adb kill-server
adb start-server
adb connect 127.0.0.1:5555
adb devices
adb -s 127.0.0.1:5555 shell screencap -p > image.png
```

### 2. 测试项目

```bash
# 检查设备
python main.py --check-devices

# 启动测试
python main.py -l DEBUG
```

### 3. 如果还有问题

提供以下信息：
1. adb devices 的输出
2. image.png 文件大小
3. Python错误信息（完整输出）
4. OpenCV版本

---

## 🐛 常见错误及解决方案

### 错误1：connection refused

```
unable to connect to 127.0.0.1:5555: Connection refused
```

**解决**：
1. 确认模拟器已启动
2. 确认ADB调试已开启
3. 尝试重启模拟器
4. 尝试使用 emulator-5555 而不是 127.0.0.1:5555

### 错误2：device offline

```
127.0.0.1:5555    offline
```

**解决**：
```bash
adb disconnect 127.0.0.1:5555
adb kill-server
adb start-server
adb connect 127.0.0.1:5555
```

### 错误3：图像文件大小为0

```
test_screenshot.png 文件大小为 0 字节
```

**解决**：
1. 确认设备ID正确
2. 尝试使用设备ID而不是IP：port
3. 确认模拟器已启动
4. 重新执行截图命令

---

**最后更新**: 2026-01-11
