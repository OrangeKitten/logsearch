"""
AI 客户端模块
负责与 AI API 交互
"""

import os
import time
from typing import Dict, Optional
from pathlib import Path


class AIClient:
    """AI 客户端"""
    
    def __init__(self, config: Dict):
        """
        初始化 AI 客户端
        
        Args:
            config: AI 配置字典
        """
        self.provider = config.get('provider', 'openai')
        self.api_key = config.get('api_key', '')
        self.model = config.get('model', 'gpt-4')
        self.max_tokens = config.get('max_tokens', 4000)
        self.temperature = config.get('temperature', 0.7)
        self.timeout = config.get('timeout', 60)
        
        # 验证 API Key
        if not self.api_key:
            raise ValueError("API Key 未配置，请在 config.yaml 中设置或通过环境变量提供")
        
        # 初始化客户端
        self.client = self._init_client()
    
    def _init_client(self):
        """初始化 API 客户端"""
        if self.provider == 'openai':
            try:
                from openai import OpenAI
                return OpenAI(api_key=self.api_key)
            except ImportError:
                raise ImportError("请安装 openai 库: pip install openai")
        
        elif self.provider == 'claude':
            try:
                from anthropic import Anthropic
                return Anthropic(api_key=self.api_key)
            except ImportError:
                raise ImportError("请安装 anthropic 库: pip install anthropic")
        
        elif self.provider == 'deepseek':
            try:
                from openai import OpenAI
                # DeepSeek 使用 OpenAI 兼容的 API
                return OpenAI(
                    api_key=self.api_key,
                    base_url="https://api.deepseek.com"
                )
            except ImportError:
                raise ImportError("请安装 openai 库: pip install openai")
        
        else:
            raise ValueError(f"不支持的 AI 提供商: {self.provider}")
    
    def analyze(self, prompt: str, retry_count: int = 3) -> str:
        """
        调用 AI 进行分析
        
        Args:
            prompt: 提示词
            retry_count: 重试次数
            
        Returns:
            AI 返回的分析结果
        """
        for attempt in range(retry_count):
            try:
                if self.provider in ['openai', 'deepseek']:
                    return self._call_openai(prompt)
                elif self.provider == 'claude':
                    return self._call_claude(prompt)
            except Exception as e:
                print(f"API 调用失败 (尝试 {attempt + 1}/{retry_count}): {e}")
                if attempt < retry_count - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                else:
                    raise
    
    def _call_openai(self, prompt: str) -> str:
        """调用 OpenAI API"""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "你是一位资深的 Android Audio 系统工程师，擅长分析和诊断 Audio 相关问题。请以 Markdown 格式输出分析结果。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            timeout=self.timeout
        )
        
        return response.choices[0].message.content
    
    def _call_claude(self, prompt: str) -> str:
        """调用 Claude API"""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            system="你是一位资深的 Android Audio 系统工程师，擅长分析和诊断 Audio 相关问题。请以 Markdown 格式输出分析结果。",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        
        return response.content[0].text
    
    def build_prompt(self, bug_description: str, timestamp: str, 
                    analysis_template: str, filtered_log: str) -> str:
        """
        构建 AI 提示词
        
        Args:
            bug_description: Bug 描述
            timestamp: 时间信息
            analysis_template: 分析流程模板
            filtered_log: 过滤后的日志
            
        Returns:
            完整的提示词
        """
        prompt = f"""请分析以下 Android Audio 问题：

【问题描述】
{bug_description}

【发生时间】
{timestamp}

【分析流程参考】
{analysis_template}

【相关日志】
{filtered_log}

请根据以上信息，分析问题的根本原因，并提供解决方案。
请以 Markdown 格式输出分析结果，包含以下部分：
1. 问题摘要
2. 根因分析
3. 关键日志证据
4. 解决方案（多个方案，标注推荐度）
5. 相关代码位置（如果能推断）
6. 调试建议
7. 置信度评估
"""
        
        return prompt
    
    def estimate_tokens(self, text: str) -> int:
        """
        估算文本的 token 数量
        
        Args:
            text: 文本内容
            
        Returns:
            估算的 token 数量
        """
        # 简单估算：英文约 4 字符/token，中文约 2 字符/token
        # 这是粗略估算，实际应使用 tiktoken 库
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text) - chinese_chars
        
        return int(chinese_chars / 2 + other_chars / 4)


if __name__ == '__main__':
    # 测试 AI 客户端（需要配置 API Key）
    test_config = {
        'provider': 'openai',
        'api_key': os.getenv('OPENAI_API_KEY', ''),
        'model': 'gpt-4',
        'max_tokens': 2000,
        'temperature': 0.7,
        'timeout': 60
    }
    
    if test_config['api_key']:
        client = AIClient(test_config)
        
        # 构建测试提示词
        prompt = client.build_prompt(
            bug_description="播放音乐时出现卡顿",
            timestamp="2026-01-17 14:30:00",
            analysis_template="检查 AudioFlinger 状态和 underrun 情况",
            filtered_log="01-17 14:29:45.123 E AudioFlinger: underrun detected"
        )
        
        print("提示词:")
        print(prompt)
        print(f"\n估算 Token 数: {client.estimate_tokens(prompt)}")
        
        # 如果需要实际调用 API，取消下面的注释
        # result = client.analyze(prompt)
        # print("\nAI 分析结果:")
        # print(result)
    else:
        print("未配置 API Key，跳过测试")
