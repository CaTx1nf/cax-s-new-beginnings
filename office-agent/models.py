"""SQLAlchemy 数据库模型"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Boolean
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class AnalysisRecord(Base):
    """文档/表格分析记录"""
    __tablename__ = "analysis_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    record_type = Column(String(50), nullable=False)  # doc / excel / contract
    filename = Column(String(300), default="")
    summary = Column(Text, default="")
    result_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class WritingRecord(Base):
    """写作生成记录"""
    __tablename__ = "writing_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    template_name = Column(String(100), default="")
    user_input = Column(Text, default="")
    generated_content = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)


class CustomTemplate(Base):
    """用户自定义写作模板"""
    __tablename__ = "custom_templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(String(300), default="")
    fields = Column(JSON, default=list)  # ["字段1", "字段2"]
    system_prompt_extra = Column(Text, default="")  # 额外的系统提示
    created_at = Column(DateTime, default=datetime.utcnow)
