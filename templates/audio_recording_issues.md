# Audio 录音问题分析流程

## 问题分类
1. 录音失败
2. 音质异常
3. 权限问题
4. 采样率不匹配

## 诊断步骤

### 1. 检查权限
- 确认 RECORD_AUDIO 权限已授予
- 检查权限请求日志
- 确认运行时权限状态

### 2. 检查 AudioRecord 状态
- 查找 AudioRecord 创建日志
- 检查初始化是否成功
- 确认采样率、通道数配置

### 3. 检查 HAL 层
- 查找 audio_hw input 相关日志
- 检查输入设备打开状态
- 确认 buffer size 配置

### 4. 检查音频源
- 确认音频源类型（MIC, VOICE_COMMUNICATION 等）
- 检查音频焦点
- 确认设备路由

## 常见问题模式

### Pattern 1: 权限被拒绝
**特征：**
- 日志中出现 "permission denied"
- AudioRecord 创建失败

**可能原因：**
- 未申请 RECORD_AUDIO 权限
- 用户拒绝权限请求
- 权限被系统撤销

**解决方案：**
- 检查 AndroidManifest.xml
- 实现运行时权限请求
- 引导用户授予权限

### Pattern 2: 录音音质异常
**特征：**
- 录音有杂音、爆音
- 音量过小或过大

**可能原因：**
- 采样率不匹配
- Buffer size 不合适
- 增益设置不当

**解决方案：**
- 调整采样率
- 优化 buffer size
- 调整音频增益

## 关键日志模式

### AudioRecord 创建
```
AudioRecord: set(): inputSource XX, sampleRate XX, format XX
AudioFlinger: createRecord() sessionId: XX
```

### 权限检查
```
AudioFlinger: permission denied: recording not allowed
```

### 录音启动
```
AudioRecord: start()
AudioFlinger: RecordThread: start
```
