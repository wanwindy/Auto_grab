## ADDED Requirements
### Requirement: 图像模板匹配
系统 SHALL 使用 OpenCV 实现基于模板匹配的图像识别功能，支持在屏幕截图中快速定位红包图标和"开"按钮。

#### Scenario: 红包图标识别
- **WHEN** 在屏幕截图中搜索红包图标
- **THEN** SHALL 使用模板匹配算法（TM_CCOEFF_NORMED）
- **AND** 返回匹配位置的坐标
- **AND** 匹配得分达到配置的阈值（默认 0.8）

#### Scenario: 开按钮识别
- **WHEN** 红包打开界面出现后
- **THEN** SHALL 在指定区域内识别"开"按钮
- **AND** 返回按钮的中心坐标
- **AND** 在 500ms 内完成识别

### Requirement: 图像识别性能优化
系统 SHALL 优化图像识别性能，支持图像预加载、区域扫描和多尺度匹配，确保快速响应。

#### Scenario: 图像模板预加载
- **WHEN** 系统启动时
- **THEN** SHALL 预加载所有模板图像（红包图标、开按钮等）
- **AND** 将图像保持在内存中避免重复加载
- **AND** 减少首次识别的延迟

#### Scenario: 限定区域扫描
- **WHEN** 已知目标的大致区域
- **THEN** SHALL 仅在指定区域内进行图像匹配
- **AND** 显著减少匹配时间

#### Scenario: 多尺度模板匹配
- **WHEN** 单一尺度匹配失败
- **THEN** SHALL 尝试多个尺度（0.8x, 1.0x, 1.2x）进行匹配
- **AND** 使用最佳匹配结果

### Requirement: 屏幕截图管理
系统 SHALL 提供高效的屏幕截图功能，支持全屏截图和区域截图，并优化截图性能。

#### Scenario: 全屏截图
- **WHEN** 需要进行图像识别时
- **THEN** SHALL 获取当前屏幕的完整截图
- **AND** 返回 OpenCV 格式的图像对象
- **AND** 在 100ms 内完成截图

#### Scenario: 区域截图
- **WHEN** 仅需要特定区域的图像
- **THEN** SHALL 仅截取指定坐标区域的屏幕
- **AND** 进一步减少截图和处理时间

### Requirement: 图像匹配结果验证
系统 SHALL 对图像匹配结果进行验证，确保匹配的准确性和可靠性，避免误识别。

#### Scenario: 匹配阈值验证
- **WHEN** 模板匹配返回结果
- **THEN** SHALL 检查匹配得分是否超过配置阈值
- **AND** 仅接受高于阈值的匹配结果
- **OR** 返回 None 表示未找到

#### Scenario: 多重匹配过滤
- **WHEN** 同一位置出现多个匹配结果
- **THEN** SHALL 选择匹配得分最高的结果
- **AND** 忽略其他低质量匹配

#### Scenario: 连续失败检测
- **WHEN** 图像识别连续失败超过 3 次
- **THEN** SHALL 标记识别模式异常
- **AND** 提示用户检查模板图像或切换到坐标模式

## MODIFIED Requirements
### Requirement: 图像缓存策略
系统 SHALL 实现智能的图像缓存策略，平衡内存占用和识别速度。

#### Scenario: 模板图像缓存
- **WHEN** 系统运行期间
- **THEN** SHALL 保持模板图像在内存中
- **AND** 避免重复从磁盘加载

#### Scenario: 截图图像缓存
- **WHEN** 同一截图在短时间内被多次使用
- **THEN** SHALL 缓存截图图像（最多保留 3 帧）
- **AND** 在缓存有效期内复用截图