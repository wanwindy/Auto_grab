# 雷电模拟器测试脚本完整指南

## 📋 测试步骤总览

1. ✅ 启动并配置雷电模拟器
2. ✅ 配置ADB连接
3. ✅ 创建多开实例
4. ✅ 测试ADB连接
5. ✅ 配置项目
6. ✅ 测试单设备
7. ✅ 测试多设备

---

## 1️⃣ 启动并配置雷电模拟器

### 1.1 启动模拟器

```
1. 找到桌面上的"雷电模拟器9"图标
2. 双击启动
3. 等待模拟器完全启动（首次启动较慢，约1-2分钟）
```

### 1.2 开启ADB调试

```
1. 找到模拟器右上角的"设置"按钮（⚙️图标）
2. 点击进入设置界面
3. 找到"其他设置"选项
4. 进入"其他设置"
5. 找到"ADB调试"选项
6. 开启"ADB调试"开关
7. 记下默认端口：5555
```

### 1.3 性能配置（可选，但推荐）

```
1. 进入设置 → "性能设置"
2. 配置参数：
   - CPU：4核心
   - 内存：4096 MB (4GB)
   - 显卡：启用GPU加速
   - 显示模式：DirectX
3. 保存设置
4. 重启模拟器
```

---

## 2️⃣ 配置ADB连接

### 2.1 打开命令提示符

**Windows:**
```
方法1：
1. 按下 Win + R 键
2. 输入 cmd
3. 按回车

方法2：
1. 在搜索栏输入"cmd"
2. 点击"命令提示符"
```

### 2.2 检查ADB是否可用

```bash
# 检查ADB版本
adb version

# 输出示例：
# Android Debug Bridge version 1.0.41
# Version 30.0.5-6687416
```

**如果提示"adb不是内部或外部命令"**，说明ADB未配置环境变量：
```bash
# 方法1：使用完整路径
cd "C:\Program Files\Python310\Scripts"
adb version

# 方法2：配置环境变量（推荐）
1. 右键"此电脑" → 属性 → 高级系统设置 → 环境变量
2. 在"系统变量"中找到"Path"
3. 点击"编辑" → "新建"
4. 添加ADB路径，如：C:\Program Files\Android\sdk\platform-tools
5. 确认保存
```

### 2.3 连接模拟器

```bash
# 连接模拟器（端口5555）
adb connect emulator-5555

# 输出示例：
# connected to emulator-5555
```

**如果连接失败**：
```bash
# 1. 检查模拟器是否已启动
# 2. 确认ADB调试已开启
# 3. 重启ADB服务
adb kill-server
adb start-server

# 4. 再次尝试连接
adb connect emulator-5555
```

### 2.4 查看已连接设备

```bash
# 查看设备列表
adb devices

# 输出示例：
# List of devices attached
# emulator-5554   device
```

**记下设备ID**：`emulator-5554`

---

## 3️⃣ 创建多开实例（可选，但推荐）

### 3.1 打开多开器

```
1. 找到模拟器右上角的"多开器"按钮（🎛️图标）
2. 点击进入多开器界面
```

### 3.2 创建新实例

```
方法1：克隆当前模拟器
1. 点击"添加模拟器"
2. 选择"克隆当前模拟器"
3. 点击"确定"
4. 等待克隆完成（约1-2分钟）

方法2：创建全新模拟器
1. 点击"添加模拟器"
2. 选择"Android 7"（推荐稳定）
3. 点击"确定"
4. 等待创建完成（约3-5分钟）
```

### 3.3 启动新实例

```
1. 在多开器界面找到新创建的模拟器
2. 点击"启动"按钮
3. 等待模拟器启动完成
```

### 3.4 确认每个实例的ADB端口

**雷电模拟器多开端口规则**：
```
第1个模拟器：5555 → device_id: emulator-5554
第2个模拟器：5557 → device_id: emulator-5556
第3个模拟器：5559 → device_id: emulator-5558
第4个模拟器：5561 → device_id: emulator-5560
第5个模拟器：5563 → device_id: emulator-5562
```

### 3.5 连接所有实例

```bash
# 连接第1个模拟器
adb connect emulator-5555

# 连接第2个模拟器（如果创建了）
adb connect emulator-5557

# 连接第3个模拟器（如果创建了）
adb connect emulator-5559

# 查看所有已连接设备
adb devices

# 输出示例：
# List of devices attached
# emulator-5554   device
# emulator-5556   device
# emulator-5558   device
```

---

## 4️⃣ 测试ADB连接

### 4.1 测试截图功能

```bash
# 截取模拟器屏幕
adb -s emulator-5554 shell screencap -p > test.png

# 如果成功，会在当前目录生成test.png文件
# 双击打开test.png，查看截图是否正常
```

### 4.2 测试点击功能

```bash
# 点击模拟器屏幕中心（1080x1920分辨率）
adb -s emulator-5554 shell input tap 540 960

# 如果成功，应该在模拟器中看到点击效果
```

### 4.3 测试设备信息

```bash
# 查看设备信息
adb -s emulator-5554 shell getprop ro.build.version.release

# 输出示例：
# 7.1.2
```

---

## 5️⃣ 配置项目

### 5.1 准备工作目录

```bash
# 打开项目目录
cd D:\Auto_grab

# 查看文件列表
dir

# 确保有以下文件：
# - main.py
# - multi_device_grab.py
# - red_packet_grabber/
# - multi_devices.yaml
```

### 5.2 配置单设备

```bash
# 1. 使用文本编辑器打开配置文件
notepad red_packet_grabber\config.yaml

# 2. 找到并修改设备ID
# 将：
device:
  device_id: ""

# 改为：
device:
  device_id: "emulator-5554"

# 3. 保存并关闭文件（Ctrl + S）
```

### 5.3 配置多设备

```bash
# 1. 打开多设备配置文件
notepad multi_devices.yaml

# 2. 根据你的实际情况修改设备列表
# 示例（如果你创建了2个模拟器）：

devices:
  - device_id: "emulator-5554"
    name: "雷电模拟器1"
    enabled: true
    config_path: "red_packet_grabber/config.yaml"
  
  - device_id: "emulator-5556"
    name: "雷电模拟器2"
    enabled: true
    config_path: "red_packet_grabber/config.yaml"

# 如果只创建了1个模拟器，只保留第1个设备配置
# 3. 保存并关闭文件（Ctrl + S）
```

### 5.4 安装Python依赖

```bash
# 安装核心依赖
pip install -r requirements.txt

# 如果遇到权限问题，使用：
pip install -r requirements.txt --user
```

---

## 6️⃣ 测试单设备

### 6.1 检查设备连接

```bash
# 使用脚本检查设备
python main.py --check-devices

# 输出示例：
# ========================================
# 已连接的设备：
# ========================================
# Device ID: emulator-5554
# Model: LDPlayer
# Android Version: 7.1.2
# ========================================
```

### 6.2 测试引擎初始化

```bash
# 启动脚本（带DEBUG日志）
python main.py -l DEBUG

# 观察输出，应该看到：
# 1. 配置加载成功
# 2. 设备连接成功
# 3. 各模块初始化完成
```

### 6.3 测试无障碍监听（可选）

**在模拟器中授予无障碍权限**：
```
1. 在模拟器中打开"设置"
2. 进入"无障碍"或"辅助功能"
3. 找到"uiautomator2"或相关应用
4. 启用无障碍服务权限
5. 点击"允许"
```

**测试无障碍监听**：
```bash
# 重新启动脚本
python main.py -l DEBUG

# 观察日志，应该看到：
# "无障碍事件监听循环已开始"
# "已启动 2 个 watcher 监听器"
```

### 6.4 测试屏幕扫描

```bash
# 如果无障碍监听失败，会自动降级到屏幕扫描
# 观察日志，应该看到：
# "屏幕扫描循环已开始"
# "屏幕监视器已启动，扫描间隔: 0.1秒"
```

---

## 7️⃣ 测试多设备

### 7.1 检查所有设备

```bash
# 确认所有设备都已连接
adb devices

# 应该看到多个设备，例如：
# List of devices attached
# emulator-5554   device
# emulator-5556   device
```

### 7.2 启动多设备系统

```bash
# 启动多设备系统（交互模式）
python multi_device_grab.py -c multi_devices.yaml --interactive
```

### 7.3 查看设备状态

```
在交互模式中输入：
>>> status

输出示例：
============================================================
多设备系统状态:
============================================================
运行状态: 运行中
全局统计: 已抢 0 个红包
运行时间: 5.2秒
设备状态: 2/2 运行中

设备详情:
------------------------------------------------------------
  ✅ 雷电模拟器1: running | 已抢 0 个红包
  ✅ 雷电模拟器2: running | 已抢 0 个红包
============================================================
```

### 7.4 控制单个设备

```
# 停止第1个设备
>>> stop emulator-5554

# 启动第1个设备
>>> start emulator-5554

# 禁用第1个设备
>>> disable emulator-5554

# 启用第1个设备
>>> enable emulator-5554
```

### 7.5 退出交互模式

```
>>> quit

# 系统会自动停止所有设备
```

---

## 🐛 常见问题排查

### Q1: adb命令找不到

**问题**：
```
'adb' 不是内部或外部命令，也不是可运行的程序或批处理文件。
```

**解决方案**：
```bash
# 方法1：使用完整路径
cd "C:\Program Files\Android\sdk\platform-tools"
adb version

# 方法2：配置环境变量
1. 右键"此电脑" → 属性 → 高级系统设置 → 环境变量
2. 编辑系统变量"Path"
3. 添加ADB路径
4. 重启命令提示符

# 方法3：安装ADB工具
# 下载地址：https://developer.android.com/studio/releases/platform-tools
# 解压到C:\Android\sdk\platform-tools
```

### Q2: adb connect失败

**问题**：
```
unable to connect to emulator-5555: Connection refused
```

**解决方案**：
```bash
# 1. 确认模拟器已启动
# 2. 确认ADB调试已开启
# 3. 重启ADB服务
adb kill-server
adb start-server

# 4. 尝试连接
adb connect emulator-5555

# 5. 如果仍然失败，重启模拟器
```

### Q3: 设备显示offline

**问题**：
```
List of devices attached
emulator-5554   offline
```

**解决方案**：
```bash
# 1. 断开连接
adb disconnect emulator-5555

# 2. 杀死ADB服务
adb kill-server

# 3. 重启模拟器

# 4. 重新连接
adb connect emulator-5555
```

### Q4: Python模块导入失败

**问题**：
```
ModuleNotFoundError: No module named 'uiautomator2'
```

**解决方案**：
```bash
# 重新安装依赖
pip install -r requirements.txt

# 如果还有问题，升级pip
python -m pip install --upgrade pip

# 然后重新安装
pip install -r requirements.txt
```

### Q5: 模拟器性能卡顿

**问题**：
模拟器运行卡顿，CPU占用高

**解决方案**：
```
1. 进入模拟器设置 → 性能设置
2. 降低CPU核心数：2-4核心
3. 降低内存：2048-3072 MB
4. 降低分辨率：720p (1280x720)
5. 关闭不必要的后台程序
```

---

## 📊 测试检查清单

### 单设备测试

- [ ] 模拟器启动成功
- [ ] ADB调试已开启
- [ ] adb连接成功
- [ ] adb devices能看到设备
- [ ] 截图功能正常
- [ ] 点击功能正常
- [ ] 配置文件已修改
- [ ] Python依赖已安装
- [ ] main.py --check-devices成功
- [ ] 脚本启动成功（无错误）
- [ ] 日志显示正常

### 多设备测试

- [ ] 创建了多个模拟器实例
- [ ] 所有实例ADB调试已开启
- [ ] 所有实例adb连接成功
- [ ] adb devices能看到所有设备
- [ ] multi_devices.yaml已配置
- [ ] multi_device_grab.py启动成功
- [ ] 所有设备状态显示running
- [ ] 交互命令正常工作

---

## 🎯 下一步

测试成功后，可以：

1. **安装玩吧APP**：
   - 在每个模拟器中下载安装玩吧APP
   - 登录账号
   - 准备测试红包

2. **准备图像模板**：
   - 在玩吧APP中找到红包界面
   - 截图并裁剪红包图标
   - 截图并裁剪"开"按钮
   - 保存到`red_packet_grabber/templates/`目录

3. **实际测试**：
   - 在玩吧APP中等待红包
   - 观察脚本是否自动检测并抢红包
   - 查看日志和统计信息

---

## 📞 需要帮助？

如果遇到问题：

1. 查看日志文件：`red_packet_grabber/logs/`
2. 检查错误信息
3. 查看文档：`README.md`、`MULTI_DEVICE_GUIDE.md`
4. 提供详细的错误信息以便排查

---

**最后更新**: 2026-01-11
