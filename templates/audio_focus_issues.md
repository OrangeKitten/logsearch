# Audio 焦点问题分析流程

## 问题分类
1. 焦点申请失败
2. 焦点抢占异常
3. 焦点释放延迟
4. 焦点仲裁错误
5. 焦点恢复失败

## 诊断步骤

### 1. 检查焦点申请流程
- 查找 `<requestAudioFocus>` 日志
- 确认申请结果（ret 值）
- 检查申请耗时是否异常
- 确认申请参数（packageName、usageId、flags）

### 2. 检查焦点仲裁逻辑
- 查找 `<focusArbitration>` 日志
- 分析当前焦点栈状态
- 确认仲裁结果是否符合预期
- 检查焦点优先级配置

### 3. 检查焦点释放
- 查找 `<abandonAudioFocus>` 日志
- 确认释放时机是否正确
- 检查是否有焦点泄漏

### 4. 检查焦点恢复
- 确认焦点恢复策略（R 类型）
- 检查恢复时机和顺序
- 验证恢复后的播放状态

## 常见问题模式

### Pattern 1: 焦点申请失败（ret=0）
**特征：**
- 日志中出现 `<requestAudioFocus>: ... ret=0`
- 应用无法播放音频

**可能原因：**
- 焦点策略配置错误
- 权限不足
- 系统焦点管理异常
- 焦点栈已满

**解决方案：**
- 检查焦点策略配置文件
- 确认应用权限
- 检查系统焦点管理服务状态
- 清理焦点栈

### Pattern 2: 焦点仲裁结果异常
**特征：**
- 仲裁结果与预期不符
- 音频播放行为异常（应该打断却没打断，或不该打断却打断了）

**可能原因：**
- 焦点优先级配置错误
- usageId 映射错误
- 仲裁规则不完善

**解决方案：**
- 检查焦点优先级配置
- 验证 usageId 定义
- 更新仲裁规则

### Pattern 3: 焦点申请耗时过长
**特征：**
- `spend time` 超过 100ms
- 用户感知到明显延迟

**可能原因：**
- 焦点管理服务负载过高
- 锁竞争
- 仲裁逻辑复杂度过高

**解决方案：**
- 优化焦点管理服务
- 减少锁持有时间
- 简化仲裁逻辑

### Pattern 4: 焦点恢复失败
**特征：**
- 仲裁结果为 R（恢复），但焦点释放后未恢复
- 之前的音频无法继续播放

**可能原因：**
- 焦点恢复回调未触发
- 应用未正确处理焦点恢复
- 焦点栈状态异常

**解决方案：**
- 检查焦点恢复回调机制
- 确认应用焦点监听器实现
- 验证焦点栈状态

## 关键日志模式

### 焦点申请日志
```
<requestAudioFocus>: packageName=com.gxa.car.commands.audio, clientId=car.audio_16, focusChangeHint=1, usageId=16(AUDIO_USAGE_ECALL), flags=0
<requestAudioFocus>: spend time 5.102969 ret=1
```

**字段说明：**
- `packageName`: 申请焦点的应用包名
- `clientId`: 客户端标识符
- `focusChangeHint`: 焦点变化提示（1=GAIN, 2=GAIN_TRANSIENT, 3=GAIN_TRANSIENT_MAY_DUCK）
- `usageId`: 音频使用场景 ID
- `spend time`: 申请耗时（单位：ms）
- `ret`: 申请结果（1=成功，0=失败）

### 焦点仲裁日志
```
<focusArbitration>: usage[context], owner 1[42] requester 16[5]
<focusArbitration>: >>>>>>>> focus arbitration: usage 1 16, result R
```

**字段说明：**
- `owner`: 当前持有焦点的 usageId 和上下文 ID
- `requester`: 请求焦点的 usageId 和上下文 ID
- `result`: 仲裁结果

**仲裁结果说明：**
- `I` (Ignore): 忽略当前焦点申请，保持原焦点不变
- `R` (Replace with Resume): 打断当前焦点，请求焦点释放后恢复原焦点
- `N` (Replace No Resume): 打断当前焦点，请求焦点释放后不恢复
- `C` (Concurrent): 兼容请求焦点，允许同时播放
- `M1` (Mix Owner Duck): 降低当前焦点持有者的播放音量
- `M2` (Mix Requester Duck): 降低请求焦点者的播放音量

### 焦点释放日志
```
<abandonAudioFocus>: packageName=com.gxa.car.commands.audio, clientId=car.audio_16
<abandonAudioFocus>: spend time 2.345678 ret=1
```

**字段说明：**
- `packageName`: 释放焦点的应用包名
- `clientId`: 客户端标识符
- `spend time`: 释放耗时（单位：ms）
- `ret`: 释放结果（1=成功，0=失败）

## 常见 Audio Usage 类型

| Usage ID | 名称 | 说明 | 典型场景 |
|----------|------|------|----------|
| 1 | AUDIO_USAGE_MEDIA | 媒体播放 | 音乐、视频 |
| 2 | AUDIO_USAGE_VOICE_COMMUNICATION | 语音通话 | 电话、VoIP |
| 3 | AUDIO_USAGE_VOICE_COMMUNICATION_SIGNALLING | 通话信令 | 拨号音、忙音 |
| 4 | AUDIO_USAGE_ALARM | 闹钟 | 闹钟提醒 |
| 5 | AUDIO_USAGE_NOTIFICATION | 通知 | 消息通知 |
| 6 | AUDIO_USAGE_NOTIFICATION_RINGTONE | 来电铃声 | 电话铃声 |
| 11 | AUDIO_USAGE_ASSISTANCE_NAVIGATION_GUIDANCE | 导航 | 导航语音 |
| 13 | AUDIO_USAGE_ASSISTANT | 语音助手 | 语音助手 |
| 16 | AUDIO_USAGE_ECALL | 紧急呼叫 | 紧急求助 |

## 分析建议

### 1. 焦点申请失败排查
- 检查 ret=0 的日志
- 确认申请时的焦点栈状态
- 检查焦点策略配置
- 验证应用权限

### 2. 焦点仲裁异常排查
- 对比实际仲裁结果与预期结果
- 检查焦点优先级配置表
- 验证 usageId 映射关系
- 分析仲裁规则逻辑

### 3. 性能问题排查
- 统计焦点申请/释放耗时
- 分析耗时超过 50ms 的操作
- 检查焦点管理服务负载
- 使用 systrace 分析线程调度

### 4. 焦点恢复问题排查
- 跟踪 R 类型仲裁的完整流程
- 确认焦点释放回调
- 检查焦点恢复回调
- 验证应用焦点监听器

## 调试命令

### 查看当前焦点栈
```bash
adb shell dumpsys audio | grep -A 20 "Audio Focus stack"
```

### 查看焦点策略配置
```bash
adb shell cat /vendor/etc/audio_focus_config.xml
```

### 实时监控焦点变化
```bash
adb logcat | grep -E "requestAudioFocus|abandonAudioFocus|focusArbitration"
```

### 模拟焦点申请
```bash
adb shell am start -a android.intent.action.VIEW -d "content://media/external/audio/media/1"
```

## 相关代码位置（参考）

- 焦点管理服务：`frameworks/av/services/audiopolicy/service/AudioPolicyService.cpp`
- 焦点仲裁逻辑：`frameworks/av/services/audiopolicy/managerdefault/AudioPolicyManager.cpp`
- 焦点客户端：`frameworks/av/media/libaudioclient/AudioManager.cpp`
- 焦点监听器：`frameworks/base/media/java/android/media/AudioManager.java`

## 置信度评估标准

- **高置信度（>80%）**：日志明确显示焦点申请失败或仲裁结果异常
- **中置信度（50-80%）**：焦点流程有异常但不明确
- **低置信度（<50%）**：焦点相关日志不完整或不清晰

