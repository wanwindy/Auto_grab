#!/bin/bash
# 雷电模拟器快速测试脚本

echo "========================================"
echo "雷电模拟器快速测试脚本"
echo "========================================"
echo

# 检查ADB是否可用
echo "[1/5] 检查ADB..."
if ! command -v adb &> /dev/null; then
    echo "❌ ADB未找到，请先配置环境变量"
    echo ""
    echo "解决方法："
    echo "1. 下载ADB工具：https://developer.android.com/studio/releases/platform-tools"
    echo "2. 解压到 /usr/local/android-sdk/platform-tools"
    echo "3. 添加到环境变量 PATH"
    exit 1
fi
echo "✅ ADB已找到"
echo

# 检查模拟器是否运行
echo "[2/5] 检查模拟器状态..."
adb devices | grep "emulator" &> /dev/null
if [ $? -ne 0 ]; then
    echo "❌ 未检测到模拟器，请先启动雷电模拟器"
    exit 1
fi
echo "✅ 模拟器正在运行"
echo

# 显示已连接设备
echo "[3/5] 已连接的设备："
echo "========================================"
adb devices
echo "========================================"
echo

# 测试截图功能
echo "[4/5] 测试截图功能..."
adb -s emulator-5554 shell screencap -p > test_screenshot.png 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ 截图失败"
else
    echo "✅ 截图成功 (test_screenshot.png)"
fi
echo

# 测试点击功能
echo "[5/5] 测试点击功能..."
adb -s emulator-5554 shell input tap 540 960 &> /dev/null
if [ $? -ne 0 ]; then
    echo "❌ 点击失败"
else
    echo "✅ 点击成功 (已点击屏幕中心)"
fi
echo

echo "========================================"
echo "测试完成！"
echo "========================================"
echo
echo "下一步："
echo "1. 安装玩吧APP到模拟器"
echo "2. 配置项目文件"
echo "3. 运行测试脚本"
echo
