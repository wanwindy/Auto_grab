# 多设备抢红包系统使用说明

## ✅ 已完成功能

### 核心功能
- ✅ 多设备管理器 (`MultiDeviceManager`)
- ✅ 独立设备控制（启动、停止、启用、禁用）
- ✅ 统一状态监控
- ✅ 设备健康检查和自动恢复
- ✅ 全局统计信息
- ✅ 事件回调机制

### 命令行工具
- ✅ 多设备启动脚本 (`multi_device_grab.py`)
- ✅ 交互式命令控制
- ✅ 实时状态查看
- ✅ 配置文件支持

---

## 📁 新增文件

| 文件 | 说明 |
|------|------|
| `red_packet_grabber/core/multi_device_manager.py` | 多设备管理器核心模块 |
| `multi_device_grab.py` | 多设备启动脚本 |
| `multi_devices.yaml` | 多设备配置文件 |
| `multi_devices_example.yaml` | 配置文件示例 |
| `MULTI_DEVICE_GUIDE.md` | 多设备使用指南 |

---

## 🚀 快速开始

### 1. 准备设备

```bash
# 启动多个模拟器（雷电、夜神、MuMu等）
# 检查设备连接
adb devices
```

### 2. 配置设备

编辑 `multi_devices.yaml`:

```yaml
devices:
  - device_id: "emulator-5554"      # 雷电模拟器
    name: "雷电模拟器1"
    enabled: true
    
  - device_id: "127.0.0.1:62001"   # 夜神模拟器
    name: "夜神模拟器1"
    enabled: true
    
  - device_id: "127.0.0.1:7555"   # MuMu模拟器
    name: "MuMu模拟器1"
    enabled: true
```

### 3. 启动系统

```bash
# 自动模式（后台运行）
python multi_device_grab.py -c multi_devices.yaml

# 交互模式（可输入命令）
python multi_device_grab.py -c multi_devices.yaml --interactive

# 查看状态
python multi_device_grab.py -c multi_devices.yaml --status
```

---

## 💻 交互命令

```
>>> help
status     - 查看所有设备状态
start      - 启动所有设备
stop       - 停止所有设备
start <id> - 启动指定设备
stop <id>  - 停止指定设备
enable <id> - 启用设备
disable <id>- 禁用设备
quit       - 退出
```

---

## 📊 代码示例

### 程序化使用

```python
from red_packet_grabber.core.multi_device_manager import MultiDeviceManager

# 创建管理器
manager = MultiDeviceManager('multi_devices.yaml')

# 添加设备
manager.add_device('emulator-5554', name='雷电模拟器1')
manager.add_device('127.0.0.1:62001', name='夜神模拟器1')

# 设置回调
def on_status_change(device_id, status):
    print(f"设备 {device_id} 状态: {status}")

manager.set_status_change_callback(on_status_change)

# 启动所有设备
manager.start_all()

# 查看状态
status = manager.get_all_status()
print(f"全局统计: 已抢 {status['global_total_grabbed']} 个红包")

# 停止所有设备
manager.stop_all()
```

### 精细化控制

```python
# 启动单个设备
manager.start_device('emulator-5554')

# 停止单个设备
manager.stop_device('emulator-5554')

# 临时禁用设备
manager.disable_device('emulator-5554')

# 重新启用设备
manager.enable_device('emulator-5554')
```

---

## 🎯 架构设计

```
┌─────────────────────────────────────────┐
│      MultiDeviceManager (管理器)          │
│  • 管理多个设备                           │
│  • 统一配置和监控                          │
│  • 设备间通信                             │
└────────────┬────────────────────────────┘
             │
    ┌────────┴────────┬────────┐
    │                 │        │
┌───▼────┐      ┌────▼────┐ ┌─▼──────┐
│ Engine │      │ Engine  │ │ Engine │
│ 设备1  │      │ 设备2   │ │ 设备3  │
└────────┘      └─────────┘ └────────┘
```

---

## 🔧 高级功能

### 设备独立配置

每个设备可以使用不同的配置文件:

```yaml
devices:
  - device_id: "emulator-5554"
    config_path: "config_fast.yaml"  # 快速配置
    
  - device_id: "127.0.0.1:62001"
    config_path: "config_slow.yaml"  # 慢速配置
```

### 健康检查和自动恢复

```yaml
global:
  enable_health_check: true
  health_check_interval: 30
  auto_restart_failed_devices: true
  max_retry_attempts: 3
  failure_wait_time: 60
```

---

## 📈 性能优化

### 资源分配建议

- 每个模拟器: 2-4 GB 内存
- 每个模拟器: 2-4 CPU核心
- 建议最多同时运行: 3-5个设备

### 扫描频率调整

```yaml
# config_fast.yaml
monitor:
  scan_interval: 0.05  # 快速扫描

# config_slow.yaml
monitor:
  scan_interval: 0.3  # 慢速扫描
```

---

## 🐛 常见问题

### 设备连接失败

```bash
# 1. 检查ADB
adb devices

# 2. 手动连接
adb connect 127.0.0.1:62001

# 3. 重启ADB
adb kill-server
adb start-server
```

### 性能问题

- 减少同时运行的设备数量
- 降低扫描频率
- 关闭不必要的后台应用
- 使用无障碍模式（比屏幕扫描更快）

---

## 📞 支持

- 完整文档: `MULTI_DEVICE_GUIDE.md`
- 项目路线图: `ROADMAP.md`
- 项目状态: `PROJECT_STATUS.md`

---

**完成时间**: 2026-01-11
**状态**: ✅ 已完成
