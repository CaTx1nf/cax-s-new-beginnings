"""大模型 API 调用封装 — OpenAI 兼容接口"""

import json
import re
import logging
from typing import Any

import httpx

from config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL

logger = logging.getLogger(__name__)

_client: httpx.AsyncClient | None = None


def get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        base = LLM_BASE_URL.rstrip("/")
        # 避免双重 /v1：如果 base_url 以 /v1 结尾，去掉它
        if base.endswith("/v1"):
            base = base[:-3]
        _client = httpx.AsyncClient(
            base_url=base,
            headers={
                "Authorization": f"Bearer {LLM_API_KEY}",
                "Content-Type": "application/json",
            },
            timeout=180.0,
        )
    return _client


async def close_client():
    global _client
    if _client and not _client.is_closed:
        await _client.aclose()
        _client = None


async def chat(prompt: str, system: str = "", temperature: float = 0.7,
               max_tokens: int = 4096) -> str:
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    body = {
        "model": LLM_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    client = get_client()
    try:
        resp = await client.post("/v1/chat/completions", json=body)
        resp.raise_for_status()
    except httpx.HTTPStatusError as e:
        logger.error("LLM API 返回错误 %s: %s", e.response.status_code, e.response.text[:500])
        raise RuntimeError(f"LLM API 错误 ({e.response.status_code}): {e.response.text[:200]}") from e
    except httpx.RequestError as e:
        logger.error("LLM API 请求失败: %s", e)
        raise RuntimeError(f"LLM API 连接失败: {e}") from e

    data = resp.json()
    msg = data.get("choices", [{}])[0].get("message", {})
    # 兼容推理模型（如 mimo、deepseek-reasoner）：优先用 content，回退 reasoning_content
    content = msg.get("content", "") or msg.get("reasoning_content", "")
    if not content:
        logger.error("LLM 返回空内容: %s", data)
        raise RuntimeError("LLM 返回空内容，请检查 API 配置或增加 max_tokens")
    return content.strip()


def parse_json_response(text: str) -> Any:
    """从 LLM 响应中稳健提取 JSON。"""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        pass

    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except (json.JSONDecodeError, ValueError):
            pass

    for start_char, end_char in [("{", "}"), ("[", "]")]:
        start = text.find(start_char)
        if start == -1:
            continue
        depth = 0
        for i in range(start, len(text)):
            if text[i] == start_char:
                depth += 1
            elif text[i] == end_char:
                depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except (json.JSONDecodeError, ValueError):
                    break

    raise ValueError(f"无法提取 JSON:\n{text[:500]}")


async def chat_stream(prompt: str, system: str = "", temperature: float = 0.7,
                      max_tokens: int = 4096):
    """流式调用 LLM，逐块 yield 文本片段。"""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    body = {
        "model": LLM_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": True,
    }

    client = get_client()
    try:
        async with client.stream("POST", "/v1/chat/completions", json=body) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line:
                    continue
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue
    except httpx.HTTPStatusError as e:
        logger.error("LLM 流式 API 返回错误 %s: %s", e.response.status_code, e.response.text[:500])
        raise RuntimeError(f"LLM API 错误 ({e.response.status_code})") from e
    except httpx.RequestError as e:
        logger.error("LLM 流式 API 请求失败: %s", e)
        raise RuntimeError(f"LLM API 连接失败: {e}") from e


async def chat_json(prompt: str, system: str = "", temperature: float = 0.7,
                    max_tokens: int = 4096) -> Any:
    raw = await chat(prompt, system, temperature, max_tokens)
    logger.debug("LLM 原始响应 (前500字): %s", raw[:500])
    try:
        return parse_json_response(raw)
    except ValueError:
        logger.error("JSON 解析失败，原始响应:\n%s", raw[:1000])
        raise
