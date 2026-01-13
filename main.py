#!/usr/bin/env python3
"""
玩吧APP自动抢红包脚本 - 主程序入口
"""

import argparse
import sys
import signal
from pathlib import Path

from red_packet_grabber.core.engine import Engine
from red_packet_grabber.utils.logger import global_logger


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='玩吧APP自动抢红包脚本',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python main.py                                    # 使用默认配置启动
  python main.py --config custom_config.yaml           # 使用自定义配置文件
  python main.py --device emulator-5554              # 使用指定设备（会覆盖配置文件）
  python main.py --log-level DEBUG                   # 设置日志级别为DEBUG
  python main.py --check-devices                     # 检查已连接的设备
        """
    )
    
    parser.add_argument(
        '-c', '--config',
        type=str,
        default='red_packet_grabber/config.yaml',
        help='配置文件路径（默认：red_packet_grabber/config.yaml）'
    )
    
    parser.add_argument(
        '-d', '--device',
        type=str,
        default=None,
        help='设备ID（会覆盖配置文件中的设置）'
    )
    
    parser.add_argument(
        '-l', '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
        default=None,
        help='日志级别（会覆盖配置文件中的设置）'
    )
    
    parser.add_argument(
        '--check-devices',
        action='store_true',
        help='检查已连接的ADB设备并退出'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='玩吧APP自动抢红包脚本 v1.0.0'
    )
    
    return parser.parse_args()


def check_devices():
    """检查已连接的设备"""
    logger = global_logger.get_logger()
    logger.info("正在检查已连接的ADB设备...")
    
    try:
        import adbutils
        
        devices = adbutils.adb.device_list()
        
        if not devices:
            logger.warning("未找到已连接的设备")
            logger.info("请确保：")
            logger.info("1. 设备已通过USB连接到电脑")
            logger.info("2. 设备已启用USB调试模式")
            logger.info("3. 已在设备上允许USB调试授权")
            return False
        
        logger.info(f"找到 {len(devices)} 个设备：")
        for device in devices:
            logger.info(f"  - 设备ID: {device.serial}")
        
        return True
        
    except Exception as e:
        logger.error(f"检查设备失败: {e}")
        return False


def main():
    """主函数"""
    # 解析命令行参数
    args = parse_arguments()
    
    # 初始化日志（使用INFO级别）
    import os
    os.makedirs('red_packet_grabber/logs', exist_ok=True)
    
    # 如果只检查设备
    if args.check_devices:
        from red_packet_grabber.utils.config_loader import ConfigLoader
        temp_loader = ConfigLoader(args.config)
        temp_config = temp_loader.load()
        logging_config = temp_loader.get_logging_config()
        if args.log_level:
            logging_config['level'] = args.log_level
        global_logger.setup(logging_config)
        
        success = check_devices()
        return 0 if success else 1
    
    # 创建引擎实例
    engine = None
    try:
        engine = Engine(args.config)
        
        # 应用命令行参数覆盖
        if args.device:
            logger = global_logger.get_logger()
            logger.info(f"命令行参数: 使用设备ID = {args.device}")
            engine.config['device']['device_id'] = args.device
        
        if args.log_level:
            logger = global_logger.get_logger()
            logger.info(f"命令行参数: 日志级别 = {args.log_level}")
            engine.config['logging']['level'] = args.log_level
        
        # 启动引擎
        if not engine.start():
            logger = global_logger.get_logger()
            logger.error("引擎启动失败")
            return 1
        
        logger = global_logger.get_logger()
        logger.info("=" * 60)
        logger.info("引擎已成功启动，正在监听红包事件...")
        logger.info("按 Ctrl+C 停止程序")
        logger.info("=" * 60)
        
        # 等待程序运行
        engine.wait()
        
        return 0
        
    except KeyboardInterrupt:
        logger = global_logger.get_logger()
        logger.info("收到停止信号，正在优雅退出...")
        
        if engine:
            engine.stop()
        
        logger.info("程序已退出")
        return 0
        
    except Exception as e:
        logger = global_logger.get_logger()
        logger.error(f"程序运行异常: {e}", exc_info=True)
        
        if engine:
            engine.stop()
        
        return 1


def setup_signal_handlers():
    """设置信号处理器"""
    def signal_handler(signum, frame):
        """信号处理函数"""
        logger = global_logger.get_logger()
        logger.info(f"收到信号 {signum}，正在退出...")
        raise KeyboardInterrupt()
    
    # 注册信号处理器（Windows和Unix系统不同）
    try:
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    except Exception:
        pass


if __name__ == '__main__':
    # 设置信号处理器
    setup_signal_handlers()
    
    # 运行主程序
    sys.exit(main())