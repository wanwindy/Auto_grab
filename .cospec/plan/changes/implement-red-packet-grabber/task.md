## 1. 目标
实现一个完整的 Python 自动抢红包脚本，用于玩吧APP内的小游戏红包场景，具备毫秒级响应速度、高可靠性和模块化设计。

## 2. 实施
- [ ] 2.1 项目初始化：创建项目目录结构 `red_packet_grabber/`，包括 `core/`、`utils/`、`templates/`、`logs/` 子目录和空 `__init__.py` 文件。
- [ ] 2.2 依赖管理：创建 `requirements.txt`，列出所有必需的依赖包（adbutils>=1.0.0、opencv-python>=4.8.0、numpy>=1.24.0、Pillow>=10.0.0、uiautomator2>=2.16.0、pyyaml>=6.0.0、loguru>=0.7.0）。
- [ ] 2.3 配置文件：创建 `config.yaml`，包含设备配置、监测配置（enable_notification、enable_screen_scan、scan_interval）、图像配置（packet_template、open_button_template、match_threshold）、坐标配置（备用坐标）、性能配置（use_fast_click、max_workers、preload_images）和日志配置。
- [ ] 2.4 日志模块：`utils/logger.py`，基于 loguru 实现日志记录功能，支持控制台输出和文件保存，支持日志级别配置。
- [ ] 2.5 配置加载器：`utils/config_loader.py`，实现 YAML 配置文件的加载、解析和验证功能，提供默认值和参数有效性检查。
- [ ] 2.6 ADB 辅助工具：`utils/adb_helper.py`，实现设备连接、屏幕截图、sendevent 快速点击（1-3ms）、常规点击（uiautomator2）、shell 命令执行等功能。
- [ ] 2.7 图像匹配工具：`utils/image_matcher.py`，基于 OpenCV 实现模板匹配功能，支持多尺度匹配、区域扫描、预加载模板、匹配结果验证和缓存策略。
- [ ] 2.8 性能优化工具：`utils/performance.py`，实现线程池管理器，支持并发任务提交和执行，管理最大线程数。
- [ ] 2.9 通知监听器：`core/notification_listener.py`，使用 uiautomator2 实现无障碍服务通知监听，捕获玩吧APP的红包通知事件并提取通知信息。
- [ ] 2.10 屏幕监视器：`core/screen_monitor.py`，实现周期性屏幕扫描功能，使用图像识别检测屏幕上是否有红包图标，支持可配置的扫描间隔。
- [ ] 2.11 红包监测模块：`core/monitor.py`，集成通知监听器和屏幕监视器，支持双模式并行监测，实现事件过滤和去重逻辑，触发回调函数。
- [ ] 2.12 自动化操作模块：`core/automation.py`，实现抢红包流程（打开红包界面、识别并点击"开"按钮、处理结果），支持快速点击和常规点击的自动切换。
- [ ] 2.13 核心引擎：`core/engine.py`，实现主控制逻辑，管理设备连接、监测模块和自动化模块，协调多线程任务执行，实现整体错误处理和恢复机制。
- [ ] 2.14 主程序入口：`main.py`，实现程序入口，加载配置、初始化引擎、处理命令行参数、优雅退出处理。
- [ ] 2.15 依赖安装：创建 `setup.sh` 和 `setup.bat` 脚本，用于自动安装项目依赖和配置环境。
- [ ] 2.16 使用文档：创建 `README.md`，包含项目介绍、功能特性、安装步骤、配置说明、使用方法、常见问题解决等内容。