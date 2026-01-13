"""
测试配置文件
"""
import pytest
import os

# 测试设备ID（可以从环境变量读取）
TEST_DEVICE_ID = os.environ.get('TEST_DEVICE_ID', '')

# 测试超时设置
DEFAULT_TIMEOUT = 10

# 测试图像尺寸
TEST_SCREEN_WIDTH = 1080
TEST_SCREEN_HEIGHT = 1920

# 测试红包区域（示例）
TEST_PACKET_REGION = (400, 800, 680, 1120)

# 测试按钮区域（示例）
TEST_BUTTON_REGION = (400, 1300, 680, 1500)


def skip_if_no_device():
    """如果没有测试设备，跳过测试"""
    if not TEST_DEVICE_ID:
        return pytest.mark.skip(reason="没有配置测试设备ID，跳过需要设备的测试")
    return pytest.mark.skipif(False, reason="有测试设备")


def requires_device():
    """标记需要设备的测试"""
    return pytest.mark.skipif(
        not TEST_DEVICE_ID,
        reason="需要配置TEST_DEVICE_ID环境变量"
    )
