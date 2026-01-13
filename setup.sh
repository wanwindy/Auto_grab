#!/bin/bash

echo "===================================="
echo "玩吧APP自动抢红包脚本 - 环境安装脚本"
echo "===================================="
echo ""

# [1/5] 检查Python环境
echo "[1/5] 检查Python环境..."
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python 3.8或更高版本"
    echo "Ubuntu/Debian: sudo apt-get install python3 python3-pip"
    echo "macOS: brew install python3"
    exit 1
fi

python3 --version
echo "Python环境检查完成"
echo ""

# [2/5] 安装项目依赖
echo "[2/5] 安装项目依赖..."
python3 -m pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "错误: 依赖安装失败"
    exit 1
fi
echo "依赖安装完成"
echo ""

# [3/5] 检查ADB环境
echo "[3/5] 检查ADB环境..."
if ! command -v adb &> /dev/null; then
    echo "警告: 未找到ADB，请确保已安装Android SDK Platform Tools"
    echo "下载地址: https://developer.android.com/studio/releases/platform-tools"
    echo ""
fi

# [4/5] 创建必要的目录
echo "[4/5] 创建必要的目录..."
mkdir -p red_packet_grabber/logs
mkdir -p red_packet_grabber/templates
echo "目录创建完成"
echo ""

# [5/5] 检查已连接的设备
echo "[5/5] 检查已连接的设备..."
python3 main.py --check-devices
if [ $? -ne 0 ]; then
    echo ""
    echo "警告: 未找到已连接的设备"
    echo "请确保："
    echo "1. 设备已通过USB连接到电脑"
    echo "2. 设备已启用USB调试模式"
    echo "3. 已在设备上允许USB调试授权"
    echo ""
fi

echo ""
echo "===================================="
echo "安装完成！"
echo "===================================="
echo ""
echo "下一步："
echo "1. 编辑 red_packet_grabber/config.yaml 配置文件，设置设备ID"
echo "2. 运行 python3 main.py 启动脚本"
echo ""
echo "如需查看使用说明，请查看 README.md 文件"
echo ""