# 多设备抢红包系统 - 快速开始指南

## 🎯 功能特性

- ✅ **多设备并发**: 同时管理多个Android设备或模拟器
- ✅ **统一管理**: 统一配置、统一启动、统一监控
- ✅ **智能降级**: 单个设备故障不影响其他设备
- ✅ **实时监控**: 实时查看所有设备状态和统计
- ✅ **交互控制**: 支持交互式命令控制

---

## 📋 支持的模拟器

| 模拟器 | 默认ADB端口 | 设备ID示例 |
|--------|-----------|-----------|
| 雷电模拟器 | 5555 | emulator-5554 |
| 夜神模拟器 | 62001 | 127.0.0.1:62001 |
| MuMu模拟器 | 7555 | 127.0.0.1:7555 |
| 天天模拟器 | 5555 | emulator-5554 |
| 逍遥模拟器 | 21503 | 127.0.0.1:21503 |
| 网易Mumu | 7555 | 127.0.0.1:7555 |
| 真实设备 | - | 设备序列号 |

---

## 🚀 快速开始

### 1. 准备模拟器

**雷电模拟器**:
```
1. 打开雷电模拟器
2. 进入设置 → 其他 → 开启ADB调试
3. 端口默认为 5555
4. 设备ID: emulator-5554
```

**夜神模拟器**:
```
1. 打开夜神模拟器
2. 进入设置 → 性能设置 → 开启Root
3. 打开命令行: 进入夜神安装目录\bin
4. 执行: nox_adb.exe connect 127.0.0.1:62001
5. 设备ID: 127.0.0.1:62001
```

**MuMu模拟器**:
```
1. 打开MuMu模拟器
2. 打开命令行: 进入MuMu安装目录\shell
3. 执行: adb connect 127.0.0.1:7555
4. 设备ID: 127.0.0.1:7555
```

### 2. 检查设备连接

```bash
# 查看所有已连接的设备
adb devices

# 输出示例:
# List of devices attached
# emulator-5554   device
# 127.0.0.1:62001   device
# 127.0.0.1:7555   device
```

### 3. 配置多设备文件

编辑 `multi_devices.yaml`:

```yaml
devices:
  # 设备1：雷电模拟器
  - device_id: "emulator-5554"
    name: "雷电模拟器1"
    enabled: true
    config_path: "red_packet_grabber/config.yaml"
  
  # 设备2：夜神模拟器
  - device_id: "127.0.0.1:62001"
    name: "夜神模拟器1"
    enabled: true
    config_path: "red_packet_grabber/config.yaml"
  
  # 设备3：MuMu模拟器
  - device_id: "127.0.0.1:7555"
    name: "MuMu模拟器1"
    enabled: true
    config_path: "red_packet_grabber/config.yaml"
```

### 4. 启动多设备系统

```bash
# 启动所有设备
python multi_device_grab.py -c multi_devices.yaml

# 交互模式启动
python multi_device_grab.py -c multi_devices.yaml --interactive

# 查看设备状态
python multi_device_grab.py -c multi_devices.yaml --status
```

---

## 💻 交互模式命令

启动后输入 `help` 查看所有命令:

```
>>> help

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
```

---

## 📊 状态监控

### 查看所有设备状态

```
>>> status

============================================================
多设备系统状态:
============================================================
运行状态: 运行中
全局统计: 已抢 15 个红包
运行时间: 1234.5秒
设备状态: 3/3 运行中

设备详情:
------------------------------------------------------------
  ✅ 雷电模拟器1: running | 已抢 8 个红包
  ✅ 夜神模拟器1: running | 已抢 5 个红包
  ✅ MuMu模拟器1: running | 已抢 2 个红包
============================================================
```

---

## 🔧 高级配置

### 自定义每个设备的配置

为每个设备创建独立的配置文件:

```yaml
# config_device1.yaml
device:
  device_id: "emulator-5554"
  max_reconnect: 10
  connect_timeout: 15

monitor:
  scan_interval: 0.05  # 更快的扫描频率

accessibility_monitor:
  enable: true

# config_device2.yaml
device:
  device_id: "127.0.0.1:62001"
  max_reconnect: 5

monitor:
  scan_interval: 0.2  # 较慢的扫描频率

accessibility_monitor:
  enable: false  # 禁用无障碍监听
```

```yaml
# multi_devices.yaml
devices:
  - device_id: "emulator-5554"
    config_path: "config_device1.yaml"
  
  - device_id: "127.0.0.1:62001"
    config_path: "config_device2.yaml"
```

---

## 🐛 常见问题

### Q1: 设备连接失败

**解决方案**:
```bash
# 1. 检查ADB是否正常
adb version

# 2. 检查设备是否连接
adb devices

# 3. 手动连接设备
adb connect 127.0.0.1:62001

# 4. 重启ADB服务
adb kill-server
adb start-server
```

### Q2: 模拟器ADB端口冲突

**解决方案**:
- 不同模拟器使用不同的ADB端口
- 雷电模拟器: 5555
- 夜神模拟器: 62001
- MuMu模拟器: 7555
- 逍遥模拟器: 21503

### Q3: 某个设备总是失败

**解决方案**:
```yaml
# 禁用有问题的设备
devices:
  - device_id: "problem_device"
    enabled: false  # 临时禁用
```

### Q4: 性能问题（CPU占用高）

**解决方案**:
```yaml
# 1. 减少扫描频率
monitor:
  scan_interval: 0.3  # 降低扫描频率

# 2. 禁用屏幕扫描，只使用无障碍监听
monitor:
  enable_screen_scan: false

# 3. 减少线程数
performance:
  max_workers: 2
```

---

## 📈 性能优化建议

### 1. 资源分配

- 每个模拟器分配 2-4 GB 内存
- 每个模拟器分配 2-4 CPU核心
- 确保宿主机有足够的CPU和内存

### 2. 网络优化

- 使用有线网络连接
- 确保模拟器网络稳定
- 避免同时下载大文件

### 3. 模拟器优化

- 关闭模拟器GPU加速（节省显卡资源）
- 降低模拟器分辨率（如720p）
- 关闭不必要的后台应用

---

## 🎯 最佳实践

1. **测试先行**: 先用1个设备测试，确认正常后再启动多个
2. **监控状态**: 定期检查设备状态，及时发现故障
3. **资源限制**: 不要同时开启太多模拟器（建议不超过3-5个）
4. **日志记录**: 定期检查日志文件，排查问题
5. **备份配置**: 保存好配置文件，方便恢复

---

## 📞 技术支持

- 项目地址: [GitHub Repository]
- 问题反馈: [GitHub Issues]
- 文档: README.md

---

**最后更新**: 2026-01-11
