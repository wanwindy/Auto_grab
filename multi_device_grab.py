#!/usr/bin/env python3
"""
多设备启动脚本
支持同时管理多个设备并发抢红包
"""

import sys
import os
import time
import argparse
import signal
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from red_packet_grabber.core.multi_device_manager import MultiDeviceManager
from red_packet_grabber.utils.logger import global_logger
import yaml


class MultiDeviceController:
    """多设备控制器"""
    
    def __init__(self, config_file: str):
        """
        初始化控制器
        
        Args:
            config_file: 多设备配置文件路径
        """
        self.config_file = config_file
        self.manager = None
        self.logger = global_logger.get_logger()
        
        # 设置日志
        self._setup_logging()
    
    def _setup_logging(self) -> None:
        """设置日志"""
        logging_config = {
            'level': 'INFO',
            'console': {
                'enabled': True,
                'format': "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>"
            },
            'file': {
                'enabled': True,
                'path': 'red_packet_grabber/logs/multi_device_{time:YYYY-MM-DD}.log',
                'rotation': '1 day',
                'retention': '7 days'
            }
        }
        
        global_logger.setup(logging_config)
    
    def start(self) -> bool:
        """启动所有设备"""
        self.logger.info("=" * 60)
        self.logger.info("多设备抢红包系统启动中...")
        self.logger.info("=" * 60)
        
        # 创建管理器
        try:
            self.manager = MultiDeviceManager(self.config_file)
        except Exception as e:
            self.logger.error(f"创建多设备管理器失败: {e}")
            return False
        
        # 设置回调
        self._setup_callbacks()
        
        # 显示设备列表
        self._show_devices()
        
        # 启动所有设备
        results = self.manager.start_all()
        
        # 显示启动结果
        self._show_start_results(results)
        
        return all(results.values())
    
    def stop(self) -> None:
        """停止所有设备"""
        self.logger.info("=" * 60)
        self.logger.info("正在停止所有设备...")
        self.logger.info("=" * 60)
        
        if self.manager:
            self.manager.stop_all()
        
        self.logger.info("=" * 60)
        self.logger.info("所有设备已停止")
        self.logger.info("=" * 60)
    
    def _setup_callbacks(self) -> None:
        """设置回调函数"""
        
        def on_status_change(device_id: str, status: str):
            """设备状态变化回调"""
            self.logger.info(f"设备 {device_id} 状态变更: {status}")
            
            # 如果设备出错，尝试恢复
            if status == "error":
                self.logger.warning(f"设备 {device_id} 发生错误，尝试恢复...")
                time.sleep(5)
                self.manager.stop_device(device_id)
                time.sleep(2)
                self.manager.start_device(device_id)
        
        def on_packet_grabbed(device_id: str, event_info: dict):
            """抢红包成功回调"""
            self.logger.info(f"🎉 设备 {device_id} 成功抢到红包！")
            
            # 显示全局统计
            status = self.manager.get_all_status()
            self.logger.info(
                f"全局统计: 已抢 {status['global_total_grabbed']} 个红包, "
                f"运行时间: {status['global_running_time']:.1f}秒"
            )
        
        self.manager.set_status_change_callback(on_status_change)
        self.manager.set_packet_grabbed_callback(on_packet_grabbed)
    
    def _show_devices(self) -> None:
        """显示设备列表"""
        status = self.manager.get_all_status()
        
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("设备列表:")
        self.logger.info("=" * 60)
        
        for device_id, device_status in status['devices'].items():
            enabled = "启用" if device_status['enabled'] else "禁用"
            device_name = device_status['name']
            
            self.logger.info(f"  [{enabled}] {device_name} ({device_id})")
        
        self.logger.info("=" * 60)
        self.logger.info(f"总设备数: {status['total_devices']}, "
                       f"已启用: {status['enabled_devices']}")
        self.logger.info("")
    
    def _show_start_results(self, results: dict) -> None:
        """显示启动结果"""
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("启动结果:")
        self.logger.info("=" * 60)
        
        for device_id, success in results.items():
            status = "✅ 成功" if success else "❌ 失败"
            self.logger.info(f"  {status} - {device_id}")
        
        self.logger.info("=" * 60)
        self.logger.info("")
    
    def show_status(self) -> None:
        """显示当前状态"""
        if not self.manager:
            self.logger.error("管理器未初始化")
            return
        
        status = self.manager.get_all_status()
        
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("多设备系统状态:")
        self.logger.info("=" * 60)
        self.logger.info(f"运行状态: {'运行中' if status['running'] else '已停止'}")
        self.logger.info(f"全局统计: 已抢 {status['global_total_grabbed']} 个红包")
        self.logger.info(f"运行时间: {status['global_running_time']:.1f}秒")
        self.logger.info(f"设备状态: {status['running_devices']}/{status['enabled_devices']} 运行中")
        self.logger.info("")
        
        # 显示每个设备的详细状态
        self.logger.info("设备详情:")
        self.logger.info("-" * 60)
        
        for device_id, device_status in status['devices'].items():
            if not device_status['enabled']:
                continue
            
            device_name = device_status['name']
            device_status_str = device_status['status']
            total_grabbed = device_status['total_grabbed']
            
            # 状态图标
            status_icon = {
                'idle': '💤',
                'starting': '🔄',
                'running': '✅',
                'stopping': '⏸️',
                'stopped': '⏹️',
                'error': '❌'
            }.get(device_status_str, '❓')
            
            self.logger.info(
                f"  {status_icon} {device_name}: {device_status_str} | "
                f"已抢 {total_grabbed} 个红包"
            )
        
        self.logger.info("=" * 60)
        self.logger.info("")
    
    def interactive_mode(self) -> None:
        """交互模式"""
        self.logger.info("进入交互模式（输入 'help' 查看命令）")
        
        while True:
            try:
                cmd = input(">>> ").strip()
                
                if not cmd:
                    continue
                
                if cmd.lower() in ['quit', 'exit', 'q']:
                    self.logger.info("退出交互模式")
                    break
                
                elif cmd.lower() in ['help', 'h', '?']:
                    self._show_help()
                
                elif cmd.lower() in ['status', 's']:
                    self.show_status()
                
                elif cmd.lower() in ['start', 'run']:
                    self.start()
                
                elif cmd.lower() in ['stop']:
                    self.stop()
                
                elif cmd.lower().startswith('start '):
                    # 启动指定设备
                    device_id = cmd[6:].strip()
                    success = self.manager.start_device(device_id)
                    self.logger.info(f"设备 {device_id} 启动{'成功' if success else '失败'}")
                
                elif cmd.lower().startswith('stop '):
                    # 停止指定设备
                    device_id = cmd[5:].strip()
                    success = self.manager.stop_device(device_id)
                    self.logger.info(f"设备 {device_id} 停止{'成功' if success else '失败'}")
                
                elif cmd.lower().startswith('enable '):
                    # 启用设备
                    device_id = cmd[7:].strip()
                    success = self.manager.enable_device(device_id)
                    self.logger.info(f"设备 {device_id} 启用{'成功' if success else '失败'}")
                
                elif cmd.lower().startswith('disable '):
                    # 禁用设备
                    device_id = cmd[8:].strip()
                    success = self.manager.disable_device(device_id)
                    self.logger.info(f"设备 {device_id} 禁用{'成功' if success else '失败'}")
                
                else:
                    self.logger.warning(f"未知命令: {cmd}（输入 'help' 查看帮助）")
                
            except KeyboardInterrupt:
                self.logger.info("\n输入 'quit' 退出")
            except Exception as e:
                self.logger.error(f"命令执行错误: {e}")
    
    def _show_help(self) -> None:
        """显示帮助信息"""
        self.logger.info("""
可用命令:
  status, s     - 显示所有设备状态
  start         - 启动所有设备
  stop          - 停止所有设备
  start <id>    - 启动指定设备
  stop <id>     - 停止指定设备
  enable <id>   - 启用指定设备
  disable <id>  - 禁用指定设备
  help, h, ?    - 显示此帮助
  quit, exit, q - 退出交互模式
        """)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='多设备抢红包系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 使用配置文件启动所有设备
  python multi_device_grab.py -c multi_devices.yaml
  
  # 进入交互模式
  python multi_device_grab.py -c multi_devices.yaml --interactive
  
  # 查看设备状态
  python multi_device_grab.py -c multi_devices.yaml --status
        """
    )
    
    parser.add_argument(
        '-c', '--config',
        type=str,
        default='multi_devices.yaml',
        help='多设备配置文件路径（默认：multi_devices.yaml）'
    )
    
    parser.add_argument(
        '-i', '--interactive',
        action='store_true',
        help='进入交互模式'
    )
    
    parser.add_argument(
        '-s', '--status',
        action='store_true',
        help='显示设备状态并退出'
    )
    
    args = parser.parse_args()
    
    # 创建控制器
    controller = MultiDeviceController(args.config)
    
    # 如果只是查看状态
    if args.status:
        controller.start()
        time.sleep(2)  # 等待初始化
        controller.show_status()
        controller.stop()
        return 0
    
    # 启动设备
    if not controller.start():
        return 1
    
    # 交互模式或自动模式
    try:
        if args.interactive:
            controller.interactive_mode()
        else:
            controller.logger.info("自动运行模式，按 Ctrl+C 停止")
            controller.manager.wait()
    
    except KeyboardInterrupt:
        controller.logger.info("\n收到停止信号，正在优雅退出...")
    
    finally:
        controller.stop()
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
