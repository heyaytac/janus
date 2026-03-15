"""
LLM客户端封装
使用Anthropic SDK调用Claude模型
"""

import json
import re
from typing import Optional, Dict, Any, List

import anthropic

from ..config import Config


class LLMClient:
    """LLM客户端 - 基于Anthropic API"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None
    ):
        self.api_key = api_key or Config.LLM_API_KEY
        self.model = model or Config.LLM_MODEL_NAME

        if not self.api_key:
            raise ValueError("LLM_API_KEY 未配置（需要Anthropic API Key）")

        self.client = anthropic.Anthropic(api_key=self.api_key)

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: Optional[Dict] = None
    ) -> str:
        """
        发送聊天请求

        Args:
            messages: 消息列表 (支持OpenAI格式: role=system/user/assistant)
            temperature: 温度参数
            max_tokens: 最大token数
            response_format: 响应格式（如JSON模式，会通过system prompt引导）

        Returns:
            模型响应文本
        """
        # 从messages中提取system消息，Anthropic API需要单独传递
        system_parts = []
        chat_messages = []

        for msg in messages:
            if msg["role"] == "system":
                system_parts.append(msg["content"])
            else:
                chat_messages.append({"role": msg["role"], "content": msg["content"]})

        system_text = "\n\n".join(system_parts) if system_parts else None

        # 如果请求JSON格式，在system prompt中引导
        if response_format and response_format.get("type") == "json_object":
            json_instruction = "You must respond with valid JSON only. No markdown, no explanation, just the JSON object."
            if system_text:
                system_text = f"{system_text}\n\n{json_instruction}"
            else:
                system_text = json_instruction

        # 确保至少有一条用户消息
        if not chat_messages:
            chat_messages = [{"role": "user", "content": "Please respond."}]

        kwargs: Dict[str, Any] = {
            "model": self.model,
            "messages": chat_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if system_text:
            kwargs["system"] = system_text

        response = self.client.messages.create(**kwargs)
        content = response.content[0].text

        # 部分模型会在content中包含<think>思考内容，需要移除
        content = re.sub(r'<think>[\s\S]*?</think>', '', content).strip()
        return content

    def chat_json(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 4096
    ) -> Dict[str, Any]:
        """
        发送聊天请求并返回JSON

        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数

        Returns:
            解析后的JSON对象
        """
        response = self.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"}
        )
        # 清理markdown代码块标记
        cleaned_response = response.strip()
        cleaned_response = re.sub(r'^```(?:json)?\s*\n?', '', cleaned_response, flags=re.IGNORECASE)
        cleaned_response = re.sub(r'\n?```\s*$', '', cleaned_response)
        cleaned_response = cleaned_response.strip()

        try:
            return json.loads(cleaned_response)
        except json.JSONDecodeError:
            raise ValueError(f"LLM返回的JSON格式无效: {cleaned_response}")
