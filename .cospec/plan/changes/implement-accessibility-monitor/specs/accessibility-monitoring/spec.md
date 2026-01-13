## ADDED Requirements
### Requirement: 无障碍事件监听
系统 SHALL 使用 uiautomator2 的 watcher 功能实现无障碍事件监听，监听玩吧APP内"红包"相关UI元素的出现和变化。

#### Scenario: 红包元素监听
- **WHEN** 玩吧APP界面出现包含"红包"文本的UI元素
- **THEN** SHALL 立即（<10ms）捕获该事件
- **AND** 触发红包点击操作
- **AND** 返回元素位置信息

#### Scenario: 开按钮监听
- **WHEN** 红包打开界面出现"开"按钮
- **THEN** SHALL 立即（<10ms）捕获该事件
- **AND** 触发开按钮点击操作
- **AND** 返回按钮位置信息

#### Scenario: 多元素同时监听
- **WHEN** 同时启用红包和开按钮监听
- **THEN** SHALL 两个监听器独立运行
- **AND** 互不干扰
- **AND** 按优先级处理事件（开按钮优先）

### Requirement: 极速响应机制
系统 SHALL 实现<20ms的总响应延迟，包括事件检测+点击操作。

#### Scenario: 事件到点击延迟测量
- **WHEN** 无障碍事件被捕获
- **THEN** SHALL 在 10ms 内完成事件处理
- **AND** 在额外 5ms 内完成 sendevent 点击
- **AND** 总延迟 < 20ms

#### Scenario: 性能监控
- **WHEN** 系统运行时
- **THEN** SHALL 实时记录每个事件的响应延迟
- **AND** 统计平均延迟、最大延迟、最小延迟
- **AND** 在日志中输出性能指标

### Requirement: 自动化点击集成
系统 SHALL 将无障碍事件监听与 sendevent 快速点击无缝集成，确保点击速度最快。

#### Scenario: 自动点击配置
- **WHEN** 捕获到UI元素事件
- **THEN** SHALL 自动提取元素的中心坐标
- **AND** 使用 sendevent 执行点击
- **AND** 失败时自动重试或回退

#### Scenario: 动态坐标调整
- **WHEN** UI元素位置发生偏移
- **THEN** SHALL 自动使用事件提供的最新坐标
- **AND** 无需手动配置

### Requirement: 降级和容错机制
系统 SHALL 提供完善的降级机制，在无障碍服务不可用时自动切换到备用方案。

#### Scenario: 无障碍权限未授予
- **WHEN** 无障碍服务权限未授予
- **THEN** SHALL 检测到权限缺失
- **AND** 自动提示用户授予权限
- **AND** 或自动切换到屏幕扫描模式

#### Scenario: 无障碍服务崩溃
- **WHEN** 无障碍服务崩溃或无响应
- **THEN** SHALL 捕获服务异常
- **AND** 自动重启服务
- **AND** 或切换到备用方案

#### Scenario: 事件监听失败
- **WHEN** 连续事件监听失败超过阈值
- **THEN** SHALL 标记无障碍模式异常
- **AND** 自动切换到屏幕扫描模式
- **AND** 记录故障日志

## MODIFIED Requirements
### Requirement: 配置管理
系统 SHALL 新增无障碍监听相关配置参数，支持灵活切换监听模式和备用方案。

#### Scenario: 无障碍监听配置
- **WHEN** 系统启动时
- **THEN** SHALL 读取 accessibility_monitor 配置段
- **AND** 配置参数包括：
  - enable（是否启用无障碍监听）
  - package_name（目标APP包名）
  - packet_keywords（红包关键词列表）
  - button_keywords（开按钮关键词列表）
  - check_interval（检查间隔，默认1.0秒）
  - fallback_to_scan（是否降级到屏幕扫描）

#### Scenario: 运行时模式切换
- **WHEN** 无障碍监听失败或被禁用
- **THEN** SHALL 自动切换到备用模式
- **AND** 继续提供服务
- **AND** 记录切换日志

### Requirement: 日志和监控
系统 SHALL 增强无障碍事件监听的日志记录，包括事件详细信息、响应时间、成功率等。

#### Scenario: 事件日志记录
- **WHEN** 捕获到无障碍事件
- **THEN** SHALL 记录：
  - 事件类型（红包/开按钮）
  - 事件时间戳
  - 元素位置和文本
  - 响应延迟
  - 是否成功点击

#### Scenario: 性能统计
- **WHEN** 系统运行期间
- **THEN** SHALL 统计：
  - 总事件捕获数
  - 成功点击数
  - 平均响应延迟
  - 最大/最小响应延迟
  - 定期输出统计报告