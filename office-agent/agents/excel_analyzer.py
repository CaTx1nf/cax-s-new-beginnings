"""表格分析 Agent — 上传 Excel/CSV，分析趋势/异常/生成报告"""

from .base import BaseAgent


class ExcelAnalyzerAgent(BaseAgent):
    name = "excel_analyzer"

    def __init__(self):
        super().__init__(temperature=0.4, max_tokens=4096)

    def build_system_prompt(self, **kwargs) -> str:
        return """你是一位资深数据分析师，擅长从表格数据中发现规律、趋势和异常。

你的能力：
1. 理解数据结构和各字段含义
2. 计算关键统计指标（均值、中位数、增长率等）
3. 发现数据趋势（上升/下降/波动）
4. 识别异常值和数据质量问题
5. 用通俗语言解读数据含义，给出可执行建议

输出要求：结论基于数据、分析有理有据、建议具体可行。"""

    def build_user_prompt(self, **kwargs) -> str:
        filename = kwargs.get("filename", "未知表格")
        text = kwargs.get("text", "")
        user_question = kwargs.get("user_question", "")
        extra = f"\n【用户特别关注】：{user_question}" if user_question else ""
        return f"""请分析以下表格数据，返回结构化分析报告。

【文件名】：{filename}
【表格数据】：
{text[:8000]}
{extra}

请严格按照以下 JSON 格式输出：

{{
  "data_overview": "数据概况（行数、列数、字段说明）",
  "key_metrics": [
    {{"name": "指标名", "value": "数值", "trend": "趋势描述"}}
  ],
  "trends": [
    "趋势1：XXX 数据呈上升/下降趋势，变化幅度约为 XX%"
  ],
  "anomalies": [
    "异常1：XXX"
  ],
  "insights": [
    "洞察1：基于数据得出的业务洞察"
  ],
  "suggestions": [
    "建议1：可执行的改进或行动建议"
  ],
  "suggested_charts": [
    {{"type": "柱状图/折线图/饼图", "data_field": "字段名", "reason": "建议用此图表展示的原因"}}
  ]
}}"""

    async def analyze(self, **kwargs) -> dict:
        return await self.run_json(**kwargs)

    async def analyze_stream(self, **kwargs):
        """流式分析，逐块 yield 原始文本。分析完成后 self.stream_result 包含结构化 JSON。"""
        async for chunk in self.run_json_stream(**kwargs):
            yield chunk
