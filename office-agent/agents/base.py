"""Agent 基类"""

import logging
from abc import ABC, abstractmethod
from typing import Any

from llm_service import chat, chat_json

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    name: str = "base"

    def __init__(self, temperature: float = 0.7, max_tokens: int = 4096):
        self.temperature = temperature
        self.max_tokens = max_tokens

    @abstractmethod
    def build_system_prompt(self, **kwargs) -> str: ...

    @abstractmethod
    def build_user_prompt(self, **kwargs) -> str: ...

    async def run_raw(self, **kwargs) -> str:
        system = self.build_system_prompt(**kwargs)
        user = self.build_user_prompt(**kwargs)
        logger.info("[%s] LLM 调用", self.name)
        return await chat(user, system, self.temperature, self.max_tokens)

    async def run_raw_stream(self, **kwargs):
        """流式调用 LLM，逐块 yield 文本片段。"""
        system = self.build_system_prompt(**kwargs)
        user = self.build_user_prompt(**kwargs)
        logger.info("[%s] LLM 流式调用", self.name)
        from llm_service import chat_stream
        async for chunk in chat_stream(user, system, self.temperature, self.max_tokens):
            yield chunk

    async def run_json(self, **kwargs) -> Any:
        system = self.build_system_prompt(**kwargs)
        user = self.build_user_prompt(**kwargs)
        logger.info("[%s] LLM 调用 (JSON)", self.name)
        return await chat_json(user, system, self.temperature, self.max_tokens)

    async def run_json_stream(self, **kwargs):
        """流式调用 LLM，逐块 yield 原始文本，最后将完整文本解析为 JSON 存入 self.stream_result。"""
        from llm_service import chat_stream, parse_json_response
        system = self.build_system_prompt(**kwargs)
        user = self.build_user_prompt(**kwargs)
        logger.info("[%s] LLM 流式调用 (JSON)", self.name)
        full_text = []
        async for chunk in chat_stream(user, system, self.temperature, self.max_tokens):
            full_text.append(chunk)
            yield chunk
        # 流结束后解析 JSON
        raw = "".join(full_text)
        try:
            self.stream_result = parse_json_response(raw)
        except ValueError:
            logger.error("流式 JSON 解析失败:\n%s", raw[:1000])
            self.stream_result = {"error": "JSON 解析失败", "raw": raw[:2000]}
