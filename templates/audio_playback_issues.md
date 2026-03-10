# Audio 播放问题分析流程

## 问题分类
1. 无声音
2. 卡顿/爆音
3. 延迟过高
4. 音量异常

## 诊断步骤

### 1. 检查 AudioFlinger 状态
- 查找 AudioFlinger 初始化日志
- 检查 Track 创建是否成功
- 确认采样率、通道数配置
- 检查 buffer size 设置

### 2. 检查 HAL 层
- 查找 audio_hw 相关日志
- 检查设备打开/关闭状态
- 确认 buffer size 配置
- 检查采样率转换

### 3. 检查性能指标
- underrun 次数统计
- latency 数值分析
- CPU 占用情况
- 线程调度状态

### 4. 检查音频路由
- 确认输出设备选择
- 检查设备切换日志
- 确认音频焦点状态

## 常见问题模式

### Pattern 1: Underrun 导致的卡顿
**特征：**
- 日志中出现 "underrun" 关键字
- AudioFlinger 报告 buffer 不足
- 可能伴随 "WARNED" 或 "ERROR" 级别日志

**可能原因：**
- CPU 负载过高
- 线程调度问题
- Buffer size 配置不当
- 音频处理算法耗时过长

**解决方案：**
- 增大 buffer size
- 提高线程优先级
- 优化音频处理流程
- 降低系统负载

### Pattern 2: 延迟过高
**特征：**
- 日志中出现 "latency" 相关警告
- 用户感知到明显的音画不同步

**可能原因：**
- Buffer size 设置过大
- 音频路径过长
- 重采样导致延迟增加

**解决方案：**
- 减小 buffer size（需权衡稳定性）
- 使用低延迟音频路径
- 优化音频处理链路

### Pattern 3: 无声音
**特征：**
- AudioTrack 创建成功但无声音输出
- 可能有 "muted" 或 "volume 0" 相关日志

**可能原因：**
- 音量设置为 0
- 音频路由错误
- HAL 层设备打开失败
- 音频焦点被其他应用占用

**解决方案：**
- 检查音量设置
- 确认音频路由正确
- 检查 HAL 层状态
- 检查音频焦点管理

## 关键日志模式

### AudioFlinger 初始化
```
AudioFlinger: loadHwModule() Loaded primary audio interface
AudioFlinger: HAL output buffer size XX frames, normal sink buffer size YY frames
```

### Track 创建
```
AudioFlinger: createTrack() sessionId: XX
AudioTrack: set(): streamType XX, sampleRate XX, format XX
```

### Underrun 检测
```
AudioFlinger: underrun detected
AudioFlinger: WARNED XX times
```

### 延迟警告
```
AudioTrack: high latency: XXX ms
```

## 分析建议
1. 优先查看 ERROR 和 FATAL 级别日志
2. 关注 underrun 和 latency 相关指标
3. 检查问题发生时间点前后的系统状态
4. 对比正常情况和异常情况的日志差异
