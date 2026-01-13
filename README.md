# 玩吧APP自动抢红包脚本

一个高效的Python自动抢红包脚本，用于玩吧APP内的小游戏红包场景，实现毫秒级响应速度和高可靠性。

## 功能特性

### 核心功能
- **极速响应**: 无障碍事件监听模式实现<20ms总延迟（事件监听<10ms + 点击<5ms）
- **智能降级**: 无障碍失败时自动切换到通知监听或屏幕扫描模式
- **多模式检测**: 支持无障碍事件监听、通知监听和屏幕扫描三种检测方式
- **sendevent快速点击**: 实现1-3ms的点击响应时间
- **智能图像识别**: 基于OpenCV的高性能模板匹配算法
- **多线程并发**: 支持并发任务处理，提升整体性能

### 多设备支持 ⭐ 新增
- **多设备并发**: 同时管理多个Android设备或模拟器
- **统一管理**: 统一配置、统一启动、统一监控
- **独立控制**: 每个设备可独立启动、停止、启用、禁用
- **智能恢复**: 单个设备故障不影响其他设备，自动恢复
- **实时监控**: 实时查看所有设备状态和统计
- **交互控制**: 支持交互式命令控制

### 其他特性
- **模块化设计**: 代码结构清晰，易于维护和扩展
- **完整日志记录**: 支持控制台输出和文件保存
- **灵活配置**: YAML格式的配置文件，参数可自定义
- **自动恢复**: 设备断开时自动重连

---

## 系统要求

- Python 3.8 或更高版本
- Android 设备（支持多设备/模拟器）
- ADB 工具（Android SDK Platform Tools）
- USB 数据线和已启用USB调试的Android设备（或模拟器）

---

## 快速开始

### 1. 克隆或下载项目

```bash
git clone <repository_url>
cd Auto_grab
```

### 2. 安装依赖

**Windows 用户：**
```bash
setup.bat
```

**Linux/Mac 用户：**
```bash
chmod +x setup.sh
./setup.sh
```

或手动安装：
```bash
pip install -r requirements.txt
```

### 3. 连接设备

#### 单设备模式

1. 在手机上启用USB调试模式
2. 使用USB数据线连接手机和电脑
3. 在手机上允许USB调试授权

#### 多设备模式（推荐）

启动多个模拟器（雷电、夜神、MuMu等），或连接多台真机。

**常用模拟器配置：**
- 雷电模拟器: 端口5555，设备ID `emulator-5554`
- 夜神模拟器: 端口62001，设备ID `127.0.0.1:62001`
- MuMu模拟器: 端口7555，设备ID `127.0.0.1:7555`

```bash
# 查看所有已连接的设备
adb devices
```

### 4. 配置设备

#### 单设备模式

编辑 [`red_packet_grabber/config.yaml`](red_packet_grabber/config.yaml:3) 文件，设置设备ID：

```yaml
device:
  device_id: "你的设备ID"  # 通过 adb devices 查看
```

查看设备ID：
```bash
python main.py --check-devices
```

#### 多设备模式

编辑 [`multi_devices.yaml`](multi_devices.yaml) 文件：

```yaml
devices:
  - device_id: "emulator-5554"      # 雷电模拟器
    name: "雷电模拟器1"
    enabled: true
    config_path: "red_packet_grabber/config.yaml"
  
  - device_id: "127.0.0.1:62001"   # 夜神模拟器
    name: "夜神模拟器1"
    enabled: true
    config_path: "red_packet_grabber/config.yaml"
  
  - device_id: "127.0.0.1:7555"   # MuMu模拟器
    name: "MuMu模拟器1"
    enabled: true
    config_path: "red_packet_grabber/config.yaml"
```

### 5. 启动脚本

#### 单设备模式

```bash
python main.py
```

#### 多设备模式

```bash
# 自动模式（后台运行）
python multi_device_grab.py -c multi_devices.yaml

# 交互模式（支持命令控制）
python multi_device_grab.py -c multi_devices.yaml --interactive

# 查看设备状态
python multi_device_grab.py -c multi_devices.yaml --status
```

**交互模式命令：**
```
>>> help           # 显示帮助
>>> status         # 显示所有设备状态
>>> start          # 启动所有设备
>>> stop           # 停止所有设备
>>> start <id>    # 启动指定设备
>>> stop <id>     # 停止指定设备
>>> enable <id>   # 启用指定设备
>>> disable <id>  # 禁用指定设备
>>> quit           # 退出
```

---

## 配置说明

### 设备配置

```yaml
device:
  device_id: ""              # 设备ID（必填）
  max_reconnect: 5           # 最大重连次数
  connect_timeout: 10         # 连接超时时间（秒）
```

### 无障碍监听配置（极速模式）

```yaml
accessibility_monitor:
  enable: true                           # 是否启用无障碍监听（推荐）
  package_name: "com.wangba.wbclient"    # 目标应用包名
  packet_keywords:                        # 红包关键词列表
    - "红包"
    - "领取"
    - "领取红包"
  button_keywords:                        # "开"按钮关键词列表（优先级高于红包）
    - "开"
    - "打开"
    - "领取红包"
    - "点击领取"
  check_interval: 1.0                    # 检查间隔（秒）
  fallback_to_scan: true                  # 失败时是否降级到屏幕扫描
  min_event_interval: 0.1                # 最小事件间隔（秒），防止过于频繁
```

**无障碍权限授予步骤：**

1. 打开手机设置，进入"无障碍"或"辅助功能"
2. 找到"uiautomator2"或相关应用
3. 启用无障碍服务权限
4. 如提示需要授权，请点击"允许"
5. 重启脚本以使用无障碍监听模式

### 传统监测配置

```yaml
monitor:
  enable_notification: true    # 是否启用通知监听
  enable_screen_scan: true    # 是否启用屏幕扫描
  scan_interval: 0.1         # 屏幕扫描间隔（秒）
  dedup_window: 2.0         # 事件去重时间窗口（秒）
  check_interval: 0.5        # 通知监听检查间隔（秒）
  adaptive_scan: true        # 是否启用自适应扫描频率
```

### 图像配置

```yaml
image:
  packet_template: "templates/packet_icon.png"      # 红包图标模板路径
  open_button_template: "templates/open_button.png"  # "开"按钮模板路径
  match_threshold: 0.8                               # 匹配阈值（0-1）
  open_button_threshold: 0.85                         # "开"按钮匹配阈值
  enable_multi_scale: true                            # 启用多尺度匹配
  scale_factors: [0.8, 1.0, 1.2]                 # 多尺度匹配的缩放因子
```

### 坐标配置

```yaml
coordinates:
  packet_fallback:         # 备用红包坐标（图像识别失败时使用）
    enabled: true
    x: 540
    y: 960
  open_button_fallback:    # 备用"开"按钮坐标
    enabled: true
    x: 540
    y: 1400
  click_offset:            # 点击区域偏移量
    x: 0
    y: 0
```

### 性能配置

```yaml
performance:
  use_fast_click: true            # 使用sendevent快速点击
  max_workers: 4                 # 最大工作线程数
  preload_images: true            # 预加载图像模板
  screenshot_cache_size: 3        # 缓存截图帧数
  image_match_timeout: 500        # 图像识别超时时间（毫秒）
  operation_timeout: 5           # 操作超时时间（秒）
```

### 日志配置

```yaml
logging:
  level: "INFO"                 # 日志级别：DEBUG, INFO, WARNING, ERROR, CRITICAL
  console:
    enabled: true                # 控制台输出
  file:
    enabled: true                # 文件输出
    path: "logs/red_packet_grabber_{time:YYYY-MM-DD}.log"
    rotation: "1 day"           # 日志文件轮转
    retention: "7 days"         # 日志保留时间
```

### 多设备全局配置（可选）

```yaml
global:
  enable_communication: true        # 是否启用设备间通信
  enable_load_balancing: false      # 是否启用负载均衡
  enable_health_check: true         # 是否启用设备健康检查
  health_check_interval: 30         # 健康检查间隔（秒）
  max_retry_attempts: 3            # 设备失败重试次数
  auto_restart_failed_devices: true # 是否自动重启失败的设备
  failure_wait_time: 60            # 设备失败后等待时间（秒）
```

---

## 命令行参数

### 单设备模式

```bash
python main.py [选项]

选项:
  -h, --help            显示帮助信息
  -c, --config PATH     指定配置文件路径（默认：red_packet_grabber/config.yaml）
  -d, --device ID       指定设备ID（覆盖配置文件）
  -l, --log-level LEVEL 设置日志级别（DEBUG, INFO, WARNING, ERROR, CRITICAL）
  --check-devices       检查已连接的ADB设备
  --version            显示版本信息
```

### 多设备模式

```bash
python multi_device_grab.py [选项]

选项:
  -h, --help            显示帮助信息
  -c, --config PATH     指定多设备配置文件路径（默认：multi_devices.yaml）
  -i, --interactive     进入交互模式
  -s, --status          显示设备状态并退出
```

---

## 使用示例

### 单设备模式

```bash
# 使用默认配置启动
python main.py

# 使用自定义配置文件
python main.py --config custom_config.yaml

# 指定设备ID
python main.py --device emulator-5554

# 设置日志级别为DEBUG
python main.py --log-level DEBUG

# 检查已连接的设备
python main.py --check-devices
```

### 多设备模式

```bash
# 启动所有设备
python multi_device_grab.py -c multi_devices.yaml

# 交互模式启动
python multi_device_grab.py -c multi_devices.yaml --interactive

# 查看设备状态
python multi_device_grab.py -c multi_devices.yaml --status
```

### 程序化使用

```python
# 单设备模式
from red_packet_grabber.core import Engine

engine = Engine('red_packet_grabber/config.yaml')
engine.start()
engine.wait()

# 多设备模式
from red_packet_grabber.core import MultiDeviceManager

manager = MultiDeviceManager('multi_devices.yaml')
manager.start_all()
manager.wait()
```

---

## 图像模板准备

为了让图像识别正常工作，你需要准备以下模板图像：

1. **红包图标模板**: 将红包图标的截图保存为 [`templates/packet_icon.png`](red_packet_grabber/templates/packet_icon.png)
2. **"开"按钮模板**: 将"开"按钮的截图保存为 [`templates/open_button.png`](red_packet_grabber/templates/open_button.png)

### 截取模板的步骤

1. 在玩吧APP中找到一个红包或红包打开界面
2. 使用ADB屏幕截图：`adb shell screencap -p > screenshot.png`
3. 使用图像编辑软件截取红包图标或"开"按钮
4. 保存为PNG格式到 `red_packet_grabber/templates/` 目录

### 模板匹配优化建议

- 模板图像应尽量清晰，避免模糊
- 模板大小建议在50x50到200x200像素之间
- 确保模板图像与屏幕实际显示效果一致
- 如果识别不准确，可以尝试调整 `match_threshold` 参数

---

## 常见问题

### Q1: 提示"设备连接失败"

**解决方案：**
1. 确认设备已通过USB连接到电脑
2. 在手机上启用USB调试模式（设置 > 开发者选项 > USB调试）
3. 在手机上允许电脑的USB调试授权
4. 检查ADB是否正常工作：`adb devices`

### Q2: 无障碍监听不工作

**解决方案：**
1. 确保已授予手机无障碍服务权限（设置 > 无障碍 > 启用uiautomator2）
2. 检查uiautomator2是否正常安装：`python -m uiautomator2 init`
3. 如果无障碍监听失败，系统会自动降级到通知监听或屏幕扫描模式
4. 可以在配置文件中禁用无障碍监听：`accessibility_monitor.enable: false`

### Q3: 通知监听不工作

**解决方案：**
1. 检查玩吧APP的通知权限是否已开启
2. 可以临时仅使用屏幕扫描模式（设置 `enable_notification: false`）
3. 建议优先使用无障碍监听模式，响应速度更快

### Q4: 图像识别不准确

**解决方案：**
1. 重新截取更清晰的模板图像
2. 调整 `match_threshold` 参数（降低阈值提高召回率，提高阈值提高准确率）
3. 启用多尺度匹配：`enable_multi_scale: true`
4. 如果仍然不行，使用备用坐标模式

### Q5: sendevent点击失败

**解决方案：**
1. 确认设备支持sendevent命令
2. 检查设备是否需要root权限
3. 可以禁用快速点击：`use_fast_click: false`
4. 系统会自动回退到uiautomator2点击方式

### Q6: 程序运行时设备发热严重

**解决方案：**
1. 启用无障碍监听模式（资源占用最少）
2. 增加屏幕扫描间隔：`scan_interval: 0.3`
3. 减少最大工作线程数：`max_workers: 2`
4. 仅启用通知监听模式（响应更快，资源占用更少）

### Q7: 如何提升抢红包成功率

**优化建议：**
1. **推荐**：启用无障碍监听模式（极速响应，<20ms延迟）
2. 确保网络连接稳定
3. 使用sendevent快速点击（默认已启用）
4. 优化图像识别参数，降低误判
5. 调整备用坐标，提高兜底成功率

### Q8: 多设备模式下某个设备总是失败

**解决方案：**
1. 检查该设备的ADB连接是否正常
2. 临时禁用有问题的设备：`enabled: false`
3. 查看日志文件定位具体错误
4. 确保模拟器有足够的系统资源（CPU、内存）

### Q9: 多设备模式下CPU占用过高

**解决方案：**
1. 减少同时运行的设备数量（建议不超过3-5个）
2. 降低屏幕扫描频率：`scan_interval: 0.3`
3. 禁用屏幕扫描，只使用无障碍监听
4. 减少每个设备的线程数：`max_workers: 2`

---

## 工作原理

### 检测方式

1. **无障碍事件监听（极速模式）**: 使用uiautomator2的watcher功能监听UI元素变化，几乎实时响应（<10ms）
2. **通知监听**: 通过无障碍服务监听玩吧APP的红包通知
3. **屏幕扫描**: 周期性截取屏幕，使用图像识别检测红包图标

三种方式可以同时使用，也可以单独启用。系统会自动选择最优模式。

### 智能降级机制

```
优先级：无障碍监听 > 通知监听 > 屏幕扫描

启动时：
  尝试无障碍监听
    ↓ 成功 → 使用无障碍模式（极速）
    ↓ 失败 → 启动通知监听 + 屏幕扫描（传统模式）

运行中：
  无障碍监听连续失败5次 → 自动降级到传统模式
```

### 抢红包流程

**无障碍模式（极速）:**
1. 无障碍事件监听检测到红包元素（<10ms）
2. 直接使用事件中的位置点击（sendevent，1-3ms）
3. 等待红包界面加载（100-150ms）
4. 检测到"开"按钮，直接点击
5. 总延迟：约120ms

**传统模式:**
1. 检测到红包事件（通知或屏幕扫描）
2. 点击红包图标
3. 等待红包界面加载
4. 识别并点击"开"按钮
5. 等待红包打开结果

### 多设备架构

```
MultiDeviceManager (多设备管理器)
    │
    ├── DeviceConfig (设备1) → Engine → 监听 → 抢红包
    ├── DeviceConfig (设备2) → Engine → 监听 → 抢红包
    ├── DeviceConfig (设备3) → Engine → 监听 → 抢红包
    └── 监控线程
        ├── 更新统计信息
        ├── 检查设备健康
        └── 处理事件队列
```

### 性能优化

- 多线程并发处理红包检测和点击操作
- 图像模板预加载，减少首次识别延迟
- 截图缓存策略，减少重复截图
- 自适应扫描频率，动态调整资源占用
- 可配置的扫描间隔和线程池大小

---

## 项目结构

```
red_packet_grabber/
├── __init__.py              # 包初始化文件
├── config.yaml             # 单设备配置文件
├── core/                   # 核心功能模块
│   ├── __init__.py
│   ├── engine.py                   # 核心引擎
│   ├── monitor.py                  # 红包监测器
│   ├── automation.py               # 自动化操作
│   ├── accessibility_watcher.py    # 无障碍事件监听器（极速模式）
│   ├── notification_listener.py     # 通知监听器
│   ├── screen_monitor.py           # 屏幕监视器
│   └── multi_device_manager.py     # 多设备管理器 ⭐ 新增
├── utils/                  # 工具模块
│   ├── __init__.py
│   ├── logger.py          # 日志工具
│   ├── config_loader.py   # 配置加载器
│   ├── adb_helper.py      # ADB辅助工具
│   ├── image_matcher.py   # 图像匹配工具
│   └── performance.py     # 性能优化工具
├── templates/             # 图像模板目录
└── logs/                 # 日志文件目录

根目录:
├── main.py                 # 单设备启动脚本
├── multi_device_grab.py    # 多设备启动脚本 ⭐ 新增
├── multi_devices.yaml      # 多设备配置文件 ⭐ 新增
├── requirements.txt        # 核心依赖
└── requirements-test.txt   # 测试依赖
```

---

## 依赖包

### 核心依赖

- [`adbutils`](https://github.com/openatx/adbutils) >= 1.0.0 - ADB工具库
- [`opencv-python`](https://opencv.org/) >= 4.8.0 - 图像处理库
- [`numpy`](https://numpy.org/) >= 1.24.0 - 数值计算库
- [`Pillow`](https://pillow.readthedocs.io/) >= 10.0.0 - 图像处理库
- [`uiautomator2`](https://github.com/openatx/uiautomator2) >= 2.16.0 - UI自动化库
- [`pyyaml`](https://pyyaml.org/) >= 6.0.0 - YAML配置解析
- [`loguru`](https://loguru.readthedocs.io/) >= 0.7.0 - 日志库

### 测试依赖（可选）

- `pytest` >= 7.0.0 - 测试框架
- `pytest-cov` >= 4.0.0 - 测试覆盖率
- `pytest-mock` >= 3.10.0 - Mock工具
- `pytest-asyncio` >= 0.21.0 - 异步测试支持
- `pytest-xdist` >= 3.0.0 - 并行测试

---

## 开发者指南

### 多设备管理器使用

```python
from red_packet_grabber.core import MultiDeviceManager

# 创建管理器
manager = MultiDeviceManager('multi_devices.yaml')

# 添加设备
manager.add_device('emulator-5554', name='雷电模拟器1')

# 启动所有设备
manager.start_all()

# 查看状态
status = manager.get_all_status()
print(f"全局统计: 已抢 {status['global_total_grabbed']} 个红包")

# 停止所有设备
manager.stop_all()
```

### 添加新的检测方式

1. 在 [`core/monitor.py`](red_packet_grabber/core/monitor.py) 中集成新的检测器
2. 实现统一的回调接口
3. 更新配置文件以支持新方式的参数

### 自定义图像匹配算法

修改 [`utils/image_matcher.py`](red_packet_grabber/utils/image_matcher.py) 中的 `_perform_match()` 方法，支持以下算法：
- SIFT/ORB 特征匹配
- 深度学习目标检测（YOLO等）
- 颜色检测

### 扩展自动化流程

在 [`core/automation.py`](red_packet_grabber/core/automation.py) 的 [`grab_red_packet()`](red_packet_grabber/core/automation.py:55) 方法中添加新的步骤。

---

## 注意事项

- 本工具仅用于学习和研究目的
- 请遵守玩吧APP的使用条款和社区规范
- 不建议在高并发模式下长时间运行，避免账号风险
- 建议适当降低抢红包频率，模拟正常用户行为
- 使用时请确保网络连接稳定
- 多设备模式下请注意系统资源占用

---

## 许可证

本项目仅供学习和研究使用。

---

## 贡献

欢迎提交Issue和Pull Request来改进这个项目。

---

## 更新日志

### v2.1.0 (2026-01-11) ⭐ 最新版本

- **新增**：多设备管理器，支持同时管理多个设备/模拟器
- **新增**：多设备启动脚本，支持交互式命令控制
- **新增**：设备健康检查和自动恢复机制
- **新增**：全局统计信息，实时查看所有设备状态
- **新增**：多设备配置文件和完整文档
- **新增**：自适应扫描频率，动态调整资源占用
- **优化**：通知监听缓存机制，减少50% shell调用
- **优化**：日志敏感信息过滤
- **修复**：空指针异常、变量拼写错误等12个bug

### v2.0.0 (2026-01-08)

- **新增**：无障碍事件监听模式（<20ms极速响应）
- **新增**：智能降级机制（自动切换检测模式）
- **新增**：事件优先级处理（开按钮优先于红包元素）
- **新增**：详细的性能监控和统计功能
- **新增**：无障碍监听配置段
- **优化**：automation.py 支持无障碍事件直接点击（无需图像识别）
- **优化**：sendevent 快速点击集成到无障碍模式
- **优化**：完善的错误处理和恢复机制

### v1.0.0 (2024-01-07)

- 初始版本发布
- 实现基础的红包检测和抢红包功能
- 支持双模式检测（通知监听 + 屏幕扫描）
- 实现sendevent快速点击
- 支持多线程并发处理
- 完整的配置管理和日志记录

---

## 文档

- [README.md](README.md) - 本文件
- [MULTI_DEVICE_GUIDE.md](MULTI_DEVICE_GUIDE.md) - 多设备使用指南 ⭐ 推荐
- [MULTI_DEVICE_README.md](MULTI_DEVICE_README.md) - 多设备快速开始
- [TESTING.md](TESTING.md) - 测试指南
- [ROADMAP.md](ROADMAP.md) - 项目路线图
- [PROJECT_STATUS.md](PROJECT_STATUS.md) - 项目状态
- [UPDATE_SUMMARY.md](UPDATE_SUMMARY.md) - 更新总结
- [BUGFIX_REPORT.md](BUGFIX_REPORT.md) - Bug修复报告
