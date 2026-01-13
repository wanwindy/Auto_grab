# 变更：实现玩吧APP自动抢红包脚本

## 原因
需要实现一个高效的 Python 自动抢红包脚本，用于玩吧APP内的小游戏红包场景，实现毫秒级响应速度和高可靠性。

## 变更内容
- 实现基于 ADB 协议的 Android 设备控制系统
- 支持无障碍服务通知监听和屏幕扫描两种检测方式
- 使用 sendevent 实现毫秒级点击响应（1-3ms）
- 集成 OpenCV 图像识别并进行性能优化
- 支持多线程并发处理提升整体性能
- 实现完整的错误处理和日志记录机制
- 使用 YAML 格式配置文件
- 采用模块化设计确保代码结构清晰

## 影响
- **受影响的规范**：自动化控制、图像识别
- **受影响的代码**：
    - `red_packet_grabber/core/engine.py`: 核心引擎实现
    - `red_packet_grabber/core/monitor.py`: 红包监测模块
    - `red_packet_grabber/core/automation.py`: 自动化操作模块
    - `red_packet_grabber/utils/adb_helper.py`: ADB 辅助工具
    - `red_packet_grabber/utils/image_matcher.py`: 图像匹配工具
    - `red_packet_grabber/utils/performance.py`: 性能优化工具
    - `red_packet_grabber/main.py`: 主程序入口
    - `red_packet_grabber/config.yaml`: 配置文件
    - `requirements.txt`: 依赖管理