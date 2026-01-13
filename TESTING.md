# 测试指南

## 测试概述

本项目包含单元测试、集成测试和端到端测试，确保代码质量和功能正确性。

---

## 📋 目录结构

```
tests/
├── __init__.py              # 测试包初始化
├── conftest.py              # pytest配置和fixture
├── test_config_loader.py    # 配置加载器测试
├── test_image_matcher.py    # 图像匹配器测试
├── test_performance.py      # 性能工具测试
└── test_integration.py      # 集成测试

tests/fixtures/              # 测试固件（图像模板等）
└── ...
```

---

## 🚀 快速开始

### 安装测试依赖

```bash
pip install pytest pytest-cov pytest-mock pytest-asyncio
```

### 运行所有测试

```bash
# 运行所有测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=red_packet_grabber --cov-report=html

# 只运行单元测试
pytest -m unit

# 只运行集成测试
pytest -m integration

# 跳过需要设备的测试
pytest -k "not requires_device"
```

### 运行特定测试

```bash
# 运行特定文件
pytest tests/test_config_loader.py

# 运行特定测试类
pytest tests/test_image_matcher.py::TestImageMatcher

# 运行特定测试方法
pytest tests/test_image_matcher.py::TestImageMatcher::test_init_image_matcher

# 显示详细输出
pytest -v
```

---

## 📝 编写测试

### 单元测试示例

```python
"""
单元测试示例
"""
import pytest
from red_packet_grabber.utils.config_loader import ConfigLoader


class TestConfigLoader:
    """配置加载器测试"""
    
    def test_load_config_success(self):
        """测试成功加载配置"""
        loader = ConfigLoader('red_packet_grabber/config.yaml')
        config = loader.load()
        
        assert config is not None
        assert 'device' in config
    
    def test_config_validation_invalid_threshold(self, tmp_path):
        """测试无效的匹配阈值"""
        import yaml
        
        # 创建临时配置文件
        config_path = tmp_path / "test_config.yaml"
        config_data = {
            'image': {
                'match_threshold': 1.5  # 无效值
            }
        }
        
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config_data, f)
        
        loader = ConfigLoader(str(config_path))
        
        with pytest.raises(ValueError):
            loader.load()
```

### 集成测试示例

```python
"""
集成测试示例
"""
import pytest
from red_packet_grabber.core.engine import Engine


@pytest.mark.integration
class TestEngineIntegration:
    """引擎集成测试"""
    
    def test_engine_initialization(self):
        """测试引擎初始化"""
        engine = Engine('red_packet_grabber/config.yaml')
        
        assert engine is not None
        assert engine.config is not None
    
    @pytest.mark.requires_device
    def test_engine_start_with_device(self):
        """测试有设备时启动引擎"""
        import os
        
        device_id = os.environ.get('TEST_DEVICE_ID')
        if not device_id:
            pytest.skip("需要配置TEST_DEVICE_ID环境变量")
        
        engine = Engine('red_packet_grabber/config.yaml')
        engine.config['device']['device_id'] = device_id
        
        success = engine.start()
        
        if success:
            assert engine.is_running()
            engine.stop()
```

---

## 🎯 测试标记

- `unit`: 单元测试（不依赖外部资源）
- `integration`: 集成测试（需要多个模块协同工作）
- `slow`: 慢速测试（执行时间较长）
- `requires_device`: 需要真实Android设备的测试

---

## 🔧 测试环境配置

### 设置测试设备

```bash
# Windows
set TEST_DEVICE_ID=your_device_serial

# Linux/Mac
export TEST_DEVICE_ID=your_device_serial
```

### 准备测试图像模板

将以下文件放入 `tests/fixtures/` 目录：

```
tests/fixtures/
├── packet_icon.png      # 红包图标截图
└── open_button.png      # "开"按钮截图
```

---

## 📊 测试覆盖率

查看覆盖率报告：

```bash
# 生成HTML报告
pytest --cov=red_packet_grabber --cov-report=html

# 打开报告
open htmlcov/index.html  # Mac
start htmlcov/index.html # Windows
```

---

## 🐛 调试测试

### 使用pdb调试

```bash
# 进入调试模式
pytest --pdb

# 在第一次失败时进入调试
pytest --pdb --maxfail=1
```

### 显示详细输出

```bash
# 显示print输出
pytest -s

# 显示详细traceback
pytest --tb=long
```

---

## 📈 持续集成

### GitHub Actions 示例

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.8
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-cov
      - name: Run tests
        run: pytest --cov=red_packet_grabber --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v2
```

---

## ✅ 测试最佳实践

1. **命名规范**:
   - 测试文件: `test_*.py` 或 `*_test.py`
   - 测试类: `Test*`
   - 测试方法: `test_*`

2. **测试结构**:
   ```python
   def test_<function>_<scenario>(self):
       # Arrange (准备)
       input_data = ...
       expected = ...
       
       # Act (执行)
       result = function_under_test(input_data)
       
       # Assert (断言)
       assert result == expected
   ```

3. **使用Fixture**:
   ```python
   @pytest.fixture
   def sample_data():
       return {...}
   
   def test_with_fixture(sample_data):
       assert sample_data['key'] == 'value'
   ```

4. **独立测试**: 每个测试应该独立运行，不依赖其他测试

5. **快速失败**: 先测试基本功能，再测试边界条件

---

## 📚 相关文档

- [Pytest官方文档](https://docs.pytest.org/)
- [测试驱动开发](https://en.wikipedia.org/wiki/Test-driven_development)
- [覆盖率最佳实践](https://coverage.readthedocs.io/)

---

## 🤝 贡献指南

提交代码时，请确保：

1. ✅ 所有测试通过
2. ✅ 新功能有对应的测试
3. ✅ 测试覆盖率不低于80%
4. ✅ 遵循代码规范

运行测试检查：

```bash
# 运行所有测试
pytest

# 检查覆盖率
pytest --cov=red_packet_grabber --cov-report=term-missing
```
