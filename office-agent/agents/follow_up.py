"""追问 Agent — 基于已有分析结果回答用户的后续问题"""

from .base import BaseAgent


class FollowUpAgent(BaseAgent):
    name = "follow_up"

    def __init__(self):
        super().__init__(temperature=0.5, max_tokens=2048)

    def build_system_prompt(self, **kwargs) -> str:
        return """你是一位专业的办公助手。用户之前上传了一份文档/表格并完成了 AI 分析。
现在用户对分析结果有后续问题，请基于原始文档内容和分析结果，准确、简洁地回答用户的问题。

回答要求：
1. 紧扣原始文档内容，不要编造信息
2. 如果问题超出文档范围，明确告知
3. 语言简洁、条理清晰"""

    def build_user_prompt(self, **kwargs) -> str:
        filename = kwargs.get("filename", "")
        raw_text = kwargs.get("raw_text", "")
        analysis_result = kwargs.get("analysis_result", "")
        user_question = kwargs.get("user_question", "")
        return f"""【原始文件】：{filename}
【文档内容】：
{raw_text[:6000]}

【之前的分析结果】：
{analysis_result[:3000]}

【用户的问题】：
{user_question}

请回答用户的问题："""

    async def answer(self, **kwargs) -> str:
        return await self.run_raw(**kwargs)

    async def answer_stream(self, **kwargs):
        """流式回答。"""
        async for chunk in self.run_raw_stream(**kwargs):
            yield chunk
