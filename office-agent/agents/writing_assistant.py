"""智能写作 Agent — 根据模板和要点生成各类办公文档"""

from .base import BaseAgent


class WritingAssistantAgent(BaseAgent):
    name = "writing_assistant"

    def __init__(self):
        super().__init__(temperature=0.7, max_tokens=4096)

    def build_system_prompt(self, **kwargs) -> str:
        template_name = kwargs.get("template_name", "公文通知")
        extra = kwargs.get("system_prompt_extra", "")
        base = f"""你是一位经验丰富的公文写作专家和文案高手，擅长撰写各类办公文档。

你正在撰写「{template_name}」类型的文档。

写作准则：
1. 语言正式规范、措辞准确、逻辑清晰
2. 结构完整，符合该类文档的标准格式
3. 内容充实，重点突出，层次分明
4. 适当使用公文惯用语和过渡词
5. 如有数据或具体信息需体现，要合理融入

你必须直接输出完整的文档正文（纯文本格式），不要输出 JSON。"""
        if extra:
            base += f"\n\n额外要求：{extra}"
        return base

    def build_user_prompt(self, **kwargs) -> str:
        template_name = kwargs.get("template_name", "公文通知")
        user_input = kwargs.get("user_input", "")
        return f"""请根据以下要求撰写一篇「{template_name}」：

【写作要求与要点】：
{user_input}

请直接输出完整文档正文。要求：
1. 标题居中
2. 正文分段、有条理
3. 结尾有落款（如发文单位、日期等，可用 XXX 代替）
4. 字数 500-2000 字"""

    async def generate(self, **kwargs) -> str:
        return await self.run_raw(**kwargs)

    async def generate_stream(self, **kwargs):
        """流式生成文档内容。"""
        async for chunk in self.run_raw_stream(**kwargs):
            yield chunk
