# 变更：实现无障碍事件监听优化方案

## 原因
当前基于视觉识别的方案存在性能瓶颈（100-300ms延迟），无法满足极致速度需求。无障碍事件监听方案可以实现<20ms的响应速度，无需任何截图和图像识别操作。

## 变更内容
- 实现基于无障碍服务的界面元素监听
- 监听"红包"相关UI元素的出现和变化
- 监听"开"按钮的出现并自动点击
- 完全移除屏幕截图和图像识别流程
- 使用 uiautomator2 的 watcher 功能实现事件监听
- 保留 sendevent 快速点击操作

## 影响
- **受影响的规范**：自动化控制、UI事件监听
- **受影响的代码**：
    - `red_packet_grabber/core/screen_monitor.py`: 降级为备用方案或移除
    - `red_packet_grabber/utils/image_matcher.py`: 降级为备用方案
    - `red_packet_grabber/core/accessibility_watcher.py`: **新增**无障碍事件监听器
    - `red_packet_grabber/core/automation.py`: 修改为使用事件监听结果
    - `red_packet_grabber/config.yaml`: 新增无障碍监听配置
    - `red_packet_grabber/engine.py`: 调整为优先使用事件监听
- **性能提升**：响应延迟从 100-300ms 降至 <20ms
- **资源占用**：显著降低，无需截图和图像处理