"""合同审查 Agent — 逐条审查合同条款，标注风险"""

from .base import BaseAgent


class ContractReviewerAgent(BaseAgent):
    name = "contract_reviewer"

    def __init__(self):
        super().__init__(temperature=0.3, max_tokens=8192)

    def build_system_prompt(self, **kwargs) -> str:
        return """你是一位资深法律顾问，拥有 15 年合同审查经验。

审查维度：
1. 【主体资格】签约方是否具备合法资质
2. 【标的范围】合同标的是否明确、范围是否清晰
3. 【价款支付】金额、付款方式、账期是否合理
4. 【履行条款】交付/服务标准、期限是否明确
5. 【违约责任】违约情形和赔偿是否对等、可执行
6. 【争议解决】管辖法院/仲裁机构是否明确
7. 【保密条款】保密范围、期限是否合理
8. 【知识产权】权属归属是否清晰
9. 【不可抗力】定义和处理方式是否合理
10. 【终止解除】解除条件、后续处理是否完善
11. 【签章生效】签署要素是否齐全
12. 【其他风险】任何其他法律风险

风险等级：
- 🔴 高风险：可能造成重大损失，必须修改
- 🟡 中风险：存在隐患，建议修改
- 🟢 低风险：可接受，建议优化
- ✅ 合规：无问题"""

    def build_user_prompt(self, **kwargs) -> str:
        filename = kwargs.get("filename", "未知合同")
        text = kwargs.get("text", "")
        return f"""请审查以下合同文本，逐条分析风险并给出修改建议。

【文件名】：{filename}
【合同文本】：
{text[:10000]}

请严格按照以下 JSON 格式输出：

{{
  "contract_type": "合同类型（如：买卖合同、服务合同、劳动合同等）",
  "parties": [
    {{"role": "甲方/乙方", "name": "名称（如文中提及）"}}
  ],
  "overall_risk": "整体风险等级（高/中/低）",
  "risk_score": 65,
  "clauses": [
    {{
      "clause_name": "条款名称",
      "original_text": "原文摘要（50字以内）",
      "risk_level": "🔴 高/🟡 中/🟢 低/✅ 合规",
      "issue": "问题描述",
      "suggestion": "修改建议"
    }}
  ],
  "missing_items": [
    "缺失条款1：说明为什么需要此条款"
  ],
  "summary": "整体审查结论（200字以内）"
}}

要求：
- 逐条审查，不要遗漏
- 风险判断要准确、建议要具体可操作
- 至少审查 8 个以上维度"""

    async def review(self, **kwargs) -> dict:
        return await self.run_json(**kwargs)

    async def review_stream(self, **kwargs):
        """流式审查，逐块 yield 原始文本。审查完成后 self.stream_result 包含结构化 JSON。"""
        async for chunk in self.run_json_stream(**kwargs):
            yield chunk
