"""文档对比 Agent — 对比两份文档，标注差异和变更"""

from .base import BaseAgent


class DocCompareAgent(BaseAgent):
    name = "doc_compare"

    def __init__(self):
        super().__init__(temperature=0.3, max_tokens=4096)

    def build_system_prompt(self, **kwargs) -> str:
        return """你是一位专业的文档审阅专家，擅长对比两份文档并精准识别差异。

你的能力：
1. 逐段对比两份文档的内容差异
2. 识别新增、删除、修改的内容
3. 分析变更的性质（实质性变更 vs 格式调整）
4. 评估变更的影响和风险

输出要求：
- 用 🟢 新增、🔴 删除、🟡 修改 标注每处变更
- 按重要性排序
- 给出变更总结和建议"""

    def build_user_prompt(self, **kwargs) -> str:
        filename_a = kwargs.get("filename_a", "文档A")
        filename_b = kwargs.get("filename_b", "文档B")
        text_a = kwargs.get("text_a", "")
        text_b = kwargs.get("text_b", "")
        return f"""请对比以下两份文档，找出所有差异。

【文档A（原始版本）】文件名：{filename_a}
{text_a[:6000]}

【文档B（修改版本）】文件名：{filename_b}
{text_b[:6000]}

请严格按照以下 JSON 格式输出：

{{
  "summary": "变更总述（100字以内）",
  "change_count": 0,
  "risk_level": "高/中/低",
  "changes": [
    {{
      "type": "新增/删除/修改",
      "section": "所在段落或章节",
      "old_text": "原文（修改/删除时填写）",
      "new_text": "新文（修改/新增时填写）",
      "impact": "影响评估",
      "risk": "高/中/低"
    }}
  ],
  "recommendations": [
    "建议1"
  ]
}}

要求：
- 逐段仔细对比，不要遗漏
- 只列出实质性差异，忽略标点、空格等微小差异
- 风险评估要客观准确"""

    async def compare(self, **kwargs) -> dict:
        return await self.run_json(**kwargs)

    async def compare_stream(self, **kwargs):
        """流式对比。"""
        async for chunk in self.run_json_stream(**kwargs):
            yield chunk
