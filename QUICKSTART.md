# 快速开始指南

## 📖 项目当前阶段

**状态**: 开发完成 - 测试准备阶段 (70%完成度)

**已完成**:
- ✅ 核心功能完整
- ✅ Bug修复完成
- ✅ 性能优化完成
- ✅ 文档完善

**待完成**:
- 🚧 测试体系（30%）
- ❌ 图像模板准备
- ❌ CI/CD配置

---

## 🎯 下一步做什么？

### **立即执行（必须）**

#### 1. 准备图像模板 ⭐⭐⭐⭐⭐
```bash
# 1. 连接Android设备并打开玩吧APP
# 2. 找到红包界面，截图：
adb shell screencap -p > screenshot.png

# 3. 使用图像编辑软件裁剪红包图标（建议100x100-200x200像素）
# 4. 同样方式准备"开"按钮

# 5. 保存到项目目录
# red_packet_grabber/templates/packet_icon.png
# red_packet_grabber/templates/open_button.png
```

#### 2. 安装测试依赖 ⭐⭐⭐⭐
```bash
pip install -r requirements.txt
pip install -r requirements-test.txt
```

#### 3. 运行基础测试 ⭐⭐⭐⭐
```bash
# 运行所有测试
pytest

# 查看覆盖率
pytest --cov=red_packet_grabber --cov-report=html
```

---

### **本周执行（重要）**

#### 1. 配置测试设备 ⭐⭐⭐⭐
```bash
# Windows
set TEST_DEVICE_ID=your_device_serial

# Linux/Mac
export TEST_DEVICE_ID=your_device_serial
```

#### 2. 完善单元测试 ⭐⭐⭐
- [ ] 配置加载器测试
- [ ] 图像匹配器测试
- [ ] ADB辅助工具测试
- [ ] 日志系统测试

#### 3. 编写集成测试 ⭐⭐⭐
- [ ] 引擎集成测试
- [ ] 监测器集成测试
- [ ] 自动化操作集成测试

---

### **本月执行（计划）**

#### 1. CI/CD配置 ⭐⭐⭐
- [ ] GitHub Actions配置
- [ ] 自动化测试流程
- [ ] 测试覆盖率报告

#### 2. 功能增强 ⭐⭐
- [ ] 多设备支持
- [ ] Web监控面板
- [ ] 通知推送

---

## 🚀 快速测试流程

### 1. 检查环境
```bash
# 检查Python版本（需要3.8+）
python --version

# 检查ADB是否安装
adb version

# 检查设备连接
adb devices
```

### 2. 配置设备
```bash
# 编辑配置文件
notepad red_packet_grabber/config.yaml  # Windows
vim red_packet_grabber/config.yaml      # Linux/Mac

# 设置设备ID
device:
  device_id: "your_device_serial_here"
```

### 3. 运行程序
```bash
# 检查设备
python main.py --check-devices

# 启动程序
python main.py
```

---

## 📊 项目进度概览

| 阶段 | 状态 | 完成度 | 优先级 |
|------|------|--------|--------|
| 核心功能 | ✅ 完成 | 100% | - |
| Bug修复 | ✅ 完成 | 100% | - |
| 性能优化 | ✅ 完成 | 100% | - |
| **图像模板** | ❌ 未开始 | 0% | ⭐⭐⭐⭐⭐ |
| **单元测试** | 🚧 进行中 | 30% | ⭐⭐⭐⭐ |
| **集成测试** | 🚧 进行中 | 30% | ⭐⭐⭐⭐ |
| CI/CD | ❌ 未开始 | 0% | ⭐⭐⭐ |
| 文档完善 | ✅ 良好 | 85% | ⭐⭐ |

---

## 🎯 本周目标

- [ ] 准备图像模板文件
- [ ] 安装测试依赖
- [ ] 运行基础测试
- [ ] 配置测试设备
- [ ] 完善关键模块测试

---

## 📞 需要帮助？

1. **查看文档**:
   - README.md - 使用说明
   - TESTING.md - 测试指南
   - PROJECT_STATUS.md - 项目状态
   - ROADMAP.md - 项目路线图

2. **常见问题**:
   - 设备连接失败 → 检查USB调试是否开启
   - 图像识别不准确 → 调整匹配阈值
   - 无障碍监听不工作 → 检查无障碍权限

3. **调试模式**:
   ```bash
   # 启用DEBUG日志
   python main.py --log-level DEBUG
   ```

---

**最后更新**: 2026-01-10
