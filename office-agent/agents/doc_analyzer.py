"""文档分析 Agent — 上传文档，提取摘要/关键信息/待办事项"""

from .base import BaseAgent


class DocAnalyzerAgent(BaseAgent):
    name = "doc_analyzer"

    def __init__(self):
        super().__init__(temperature=0.4, max_tokens=4096)

    def build_system_prompt(self, **kwargs) -> str:
        return """你是一位专业的文档分析师，擅长快速阅读和提炼各类文档的核心信息。

你的能力：
1. 准确概括文档主旨和核心观点
2. 提取关键数据、时间、人名、地点等实体信息
3. 识别文档中的行动项和待办事项
4. 判断文档类型和紧急程度
5. 发现文档中的矛盾或遗漏

输出要求：条理清晰、重点突出、语言精练。"""

    def build_user_prompt(self, **kwargs) -> str:
        filename = kwargs.get("filename", "未知文件")
        text = kwargs.get("text", "")
        return f"""请分析以下文档内容，返回结构化分析报告。

【文件名】：{filename}
【文档内容】：
{text[:8000]}

请严格按照以下 JSON 格式输出：

{{
  "doc_type": "文档类型（如：通知、报告、合同、方案、邮件等）",
  "title": "文档标题或主旨",
  "summary": "200字以内的内容摘要",
  "key_points": [
    "关键信息1",
    "关键信息2"
  ],
  "entities": {{
    "people": ["人名1", "人名2"],
    "dates": ["日期1"],
    "organizations": ["机构1"],
    "numbers": ["关键数据1"]
  }},
  "action_items": [
    "待办事项1（含截止时间，如有）"
  ],
  "urgency": "紧急程度（高/中/低）",
  "suggestions": [
    "建议1"
  ]
}}"""

    async def analyze(self, **kwargs) -> dict:
        return await self.run_json(**kwargs)

    async def analyze_stream(self, **kwargs):
        """流式分析，逐块 yield 原始文本。分析完成后 self.stream_result 包含结构化 JSON。"""
        async for chunk in self.run_json_stream(**kwargs):
            yield chunk
