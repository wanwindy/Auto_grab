# 多设备抢红包系统 - 实现总结

## ✅ 已完成功能

### 1. 多设备管理器 (`MultiDeviceManager`)

**核心功能**:
- ✅ 同时管理多个Android设备或模拟器
- ✅ 独立控制每个设备（启动、停止、启用、禁用）
- ✅ 统一配置和监控
- ✅ 设备健康检查和自动恢复
- ✅ 全局统计信息
- ✅ 事件回调机制

**主要方法**:
```python
# 添加设备
manager.add_device(device_id, config_path, name, enabled)

# 启动/停止设备
manager.start_device(device_id)
manager.stop_device(device_id)

# 批量操作
manager.start_all()
manager.stop_all()

# 状态查询
status = manager.get_device_status(device_id)
all_status = manager.get_all_status()

# 启用/禁用设备
manager.enable_device(device_id)
manager.disable_device(device_id)
```

---

### 2. 设备配置类 (`DeviceConfig`)

**属性**:
- `device_id`: 设备ID
- `config_path`: 配置文件路径
- `name`: 设备名称
- `enabled`: 是否启用
- `status`: 运行状态
- `engine`: Engine实例
- `total_grabbed`: 抢红包数量统计

---

### 3. 多设备启动脚本 (`multi_device_grab.py`)

**功能**:
- ✅ 命令行参数支持
- ✅ 自动模式（后台运行）
- ✅ 交互模式（命令控制）
- ✅ 状态查看
- ✅ 优雅退出

**使用方式**:
```bash
# 自动模式
python multi_device_grab.py -c multi_devices.yaml

# 交互模式
python multi_device_grab.py -c multi_devices.yaml --interactive

# 查看状态
python multi_device_grab.py -c multi_devices.yaml --status
```

---

### 4. 配置文件支持

**配置格式**:
```yaml
devices:
  - device_id: "emulator-5554"
    name: "雷电模拟器1"
    enabled: true
    config_path: "red_packet_grabber/config.yaml"
  
  - device_id: "127.0.0.1:62001"
    name: "夜神模拟器1"
    enabled: true
    config_path: "red_packet_grabber/config.yaml"

global:
  enable_health_check: true
  health_check_interval: 30
  auto_restart_failed_devices: true
```

---

### 5. 交互命令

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

## 🎯 工作原理

### 架构设计

```
┌─────────────────────────────────────────┐
│      MultiDeviceManager (管理器)        │
│  • 管理多个设备                          │
│  • 统一配置和监控                         │
│  • 设备间通信                            │
│  • 健康检查和恢复                         │
└────────────┬────────────────────────────┘
             │
    ┌────────┴────────┬────────┬────────┐
    │                │        │        │
┌───▼────┐     ┌────▼────┐ ┌─▼─────┐ ┌─▼──────┐
│ Engine │     │ Engine  │ │Engine │ │ Engine  │
│设备1   │     │ 设备2   │ │设备3  │ │ 设备4   │
└────────┘     └─────────┘ └───────┘ └─────────┘
   雷电          夜神        MuMu      真机
  模拟器         模拟器      模拟器
```

### 启动流程

```
1. 加载配置文件
   ↓
2. 创建设备列表
   ↓
3. 为每个设备创建Engine实例
   ↓
4. 设置回调函数
   - on_status_change: 设备状态变化
   - on_packet_grabbed: 抢红包成功
   ↓
5. 启动监控线程
   - 更新统计信息
   - 检查设备健康状态
   - 处理事件队列
   ↓
6. 启动所有设备
   ↓
7. 进入运行模式
```

### 监控循环

```python
_monitor_loop():
    while running:
        # 1. 更新统计信息
        _update_statistics()
        
        # 2. 检查设备健康
        _check_device_health()
        
        # 3. 处理事件队列
        _process_events()
        
        # 4. 等待
        sleep(5.0)
```

---

## 📊 使用示例

### 示例1: 基本使用

```python
from red_packet_grabber.core.multi_device_manager import MultiDeviceManager

# 创建管理器
manager = MultiDeviceManager('multi_devices.yaml')

# 启动所有设备
manager.start_all()

# 等待运行
manager.wait()

# 停止所有设备
manager.stop_all()
```

### 示例2: 精细化控制

```python
# 添加设备
manager.add_device('emulator-5554', name='雷电模拟器1')
manager.add_device('127.0.0.1:62001', name='夜神模拟器1')

# 启动指定设备
manager.start_device('emulator-5554')

# 查看状态
status = manager.get_device_status('emulator-5554')
print(f"已抢 {status['total_grabbed']} 个红包")

# 停止指定设备
manager.stop_device('emulator-5554')
```

### 示例3: 回调函数

```python
# 状态变化回调
def on_status_change(device_id, status):
    print(f"设备 {device_id} 状态: {status}")
    if status == "error":
        # 尝试恢复
        manager.stop_device(device_id)
        manager.start_device(device_id)

# 抢红包成功回调
def on_packet_grabbed(device_id, event_info):
    print(f"🎉 设备 {device_id} 抢到红包！")

# 设置回调
manager.set_status_change_callback(on_status_change)
manager.set_packet_grabbed_callback(on_packet_grabbed)
```

---

## 🔧 高级功能

### 1. 设备独立配置

```yaml
# config_fast.yaml - 快速配置
monitor:
  scan_interval: 0.05
  enable_screen_scan: true

# config_slow.yaml - 慢速配置
monitor:
  scan_interval: 0.3
  enable_screen_scan: false

# multi_devices.yaml
devices:
  - device_id: "emulator-5554"
    config_path: "config_fast.yaml"
  
  - device_id: "127.0.0.1:62001"
    config_path: "config_slow.yaml"
```

### 2. 健康检查和自动恢复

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

| 设备数量 | 推荐内存 | 推荐CPU核心 |
|---------|---------|-----------|
| 1-2个 | 8-16 GB | 4-8核 |
| 3-5个 | 16-32 GB | 8-16核 |
| 5-10个 | 32-64 GB | 16-32核 |

### 优化建议

1. **降低扫描频率**:
```yaml
monitor:
  scan_interval: 0.3  # 降低到0.3秒
```

2. **禁用屏幕扫描**:
```yaml
monitor:
  enable_screen_scan: false
  enable_notification: true
  accessibility_monitor:
    enable: true
```

3. **减少线程数**:
```yaml
performance:
  max_workers: 2
```

---

## 🚀 快速开始

### 1. 准备模拟器

```bash
# 启动多个模拟器（雷电、夜神、MuMu等）
# 检查设备连接
adb devices
```

### 2. 配置文件

编辑 `multi_devices.yaml`:

```yaml
devices:
  - device_id: "emulator-5554"
    name: "雷电模拟器1"
    enabled: true
  
  - device_id: "127.0.0.1:62001"
    name: "夜神模拟器1"
    enabled: true
  
  - device_id: "127.0.0.1:7555"
    name: "MuMu模拟器1"
    enabled: true
```

### 3. 启动

```bash
# 自动模式
python multi_device_grab.py -c multi_devices.yaml

# 交互模式
python multi_device_grab.py -c multi_devices.yaml --interactive
```

---

## 📁 文件结构

```
red_packet_grabber/core/
└── multi_device_manager.py  # 多设备管理器

根目录:
├── multi_device_grab.py      # 启动脚本
├── multi_devices.yaml        # 配置文件
├── multi_devices_example.yaml # 配置示例
├── MULTI_DEVICE_GUIDE.md     # 使用指南
└── MULTI_DEVICE_README.md    # 快速开始
```

---

## 🎉 总结

**实现的功能**:
- ✅ 多设备并发抢红包
- ✅ 统一管理和监控
- ✅ 独立设备控制
- ✅ 健康检查和自动恢复
- ✅ 交互式命令控制
- ✅ 全局统计信息
- ✅ 完善的文档

**支持的场景**:
- ✅ 多开模拟器
- ✅ 真机多台
- ✅ 模拟器+真机混合

**性能特点**:
- ✅ 独立线程，互不干扰
- ✅ 资源占用可控
- ✅ 故障自动恢复

**使用简单**:
- ✅ 配置文件驱动
- ✅ 命令行工具
- ✅ 交互式控制

---

**完成时间**: 2026-01-11
**状态**: ✅ 已完成并可用
