"""项目配置"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data" / "office.db"
DB_URL = f"sqlite:///{DB_PATH}"
EXPORT_DIR = BASE_DIR / "exports"
UPLOAD_DIR = BASE_DIR / "uploads"

# 大模型 API
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")

API_PORT = int(os.getenv("API_PORT", "8000"))
FRONTEND_PORT = int(os.getenv("FRONTEND_PORT", "8501"))

# 写作模板
WRITING_TEMPLATES = {
    "公文通知": {
        "description": "正式通知、公告、通报",
        "fields": ["发文单位", "标题", "主送对象", "正文要点", "落款"],
        "example": "关于XXX的通知",
    },
    "工作邮件": {
        "description": "正式工作邮件",
        "fields": ["收件人", "主题", "正文要点", "语气（正式/友好）"],
        "example": "关于项目进度汇报",
    },
    "工作报告": {
        "description": "工作总结、调研报告、分析报告",
        "fields": ["报告类型", "主题", "关键数据/要点", "结论建议"],
        "example": "2025年度工作总结",
    },
    "会议纪要": {
        "description": "会议记录与决议",
        "fields": ["会议主题", "参会人员", "讨论要点", "决议事项"],
        "example": "第X次部门例会纪要",
    },
    "活动策划": {
        "description": "活动方案、策划书",
        "fields": ["活动名称", "目的", "时间地点", "预算", "流程"],
        "example": "校园文化节活动策划",
    },
    "申请/请示": {
        "description": "请假、审批、资源申请",
        "fields": ["申请人", "申请事项", "理由说明", "期望结果"],
        "example": "关于XXX的请示",
    },
}

# 合同审查关注点
CONTRACT_REVIEW_POINTS = [
    "主体资格与签约资质",
    "合同标的与范围",
    "价款与支付条款",
    "履行期限与方式",
    "违约责任与赔偿",
    "争议解决条款",
    "保密条款",
    "知识产权归属",
    "不可抗力条款",
    "合同解除与终止",
    "附件与补充协议",
    "签章与生效条件",
]
