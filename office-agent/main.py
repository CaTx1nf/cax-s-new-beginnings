"""FastAPI 后端 — 智能办公助手 API"""

import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

import db
from models import AnalysisRecord, WritingRecord, CustomTemplate
from agents import DocAnalyzerAgent, ExcelAnalyzerAgent, WritingAssistantAgent, ContractReviewerAgent, FollowUpAgent, DocCompareAgent
from file_parser import parse_uploaded_file, parse_to_dataframe

# 日志配置：强制 UTF-8 输出，解决 Windows 终端中文乱码
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# Agent 实例
doc_agent = DocAnalyzerAgent()
excel_agent = ExcelAnalyzerAgent()
writing_agent = WritingAssistantAgent()
contract_agent = ContractReviewerAgent()
followup_agent = FollowUpAgent()
compare_agent = DocCompareAgent()


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    logger.info("数据库就绪")
    yield
    from llm_service import close_client
    await close_client()

app = FastAPI(title="OfficeAI — 智能办公助手", version="2.0.0", lifespan=lifespan)


# ---------- 请求/响应模型 ----------

class WriteRequest(BaseModel):
    template_name: str = Field(..., description="模板名称")
    user_input: str = Field(..., description="写作要求和要点")
    system_prompt_extra: str = Field(default="", description="自定义模板额外指令")


class ExportRequest(BaseModel):
    record_id: int
    record_type: str  # doc / excel / contract


# ---------- 文档分析 ----------

@app.post("/api/analyze-doc")
async def analyze_doc(file: UploadFile = File(...)):
    """上传文档 → 解析文本 → AI 分析 → 返回结构化报告。"""
    logger.info("收到文档分析请求: %s", file.filename)
    content = await file.read()
    try:
        text = parse_uploaded_file(content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        result = await doc_agent.analyze(filename=file.filename, text=text)
    except Exception as e:
        logger.exception("文档分析失败", exc_info=True)
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")

    # 存库
    session = db.get_session()
    try:
        record = AnalysisRecord(
            record_type="doc",
            filename=file.filename or "",
            summary=result.get("summary", ""),
            result_json=result,
        )
        session.add(record)
        session.commit()
        record_id = record.id
    except Exception as e:
        session.rollback()
        logger.exception("数据库保存失败", exc_info=True)
        raise HTTPException(status_code=500, detail=f"保存失败: {str(e)}")
    finally:
        session.close()

    return {"record_id": record_id, "result": result, "raw_text_preview": text[:500]}


# ---------- 表格分析 ----------

@app.post("/api/analyze-excel")
async def analyze_excel(
    file: UploadFile = File(...),
    user_question: str = Form(default=""),
):
    """上传表格 → 解析数据 → AI 分析 → 返回报告（含原始数据供图表）。"""
    logger.info("收到表格分析请求: %s", file.filename)
    content = await file.read()
    try:
        text = parse_uploaded_file(content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # 同时解析 DataFrame 供前端图表
    df_data = parse_to_dataframe(content, file.filename or "")

    try:
        result = await excel_agent.analyze(
            filename=file.filename, text=text, user_question=user_question
        )
    except Exception as e:
        logger.exception("表格分析失败", exc_info=True)
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")

    session = db.get_session()
    try:
        record = AnalysisRecord(
            record_type="excel",
            filename=file.filename or "",
            summary=result.get("data_overview", ""),
            result_json=result,
        )
        session.add(record)
        session.commit()
        record_id = record.id
    except Exception as e:
        session.rollback()
        logger.exception("数据库保存失败", exc_info=True)
        raise HTTPException(status_code=500, detail=f"保存失败: {str(e)}")
    finally:
        session.close()

    return {
        "record_id": record_id,
        "result": result,
        "raw_text_preview": text[:500],
        "chart_data": df_data,
    }


# ---------- 流式分析（SSE） ----------

def _make_analysis_sse(agent, record_type: str, filename: str, extra_done: dict = None, raw_text: str = "", **agent_kwargs):
    """通用 SSE 事件生成器：流式输出原始文本 → 最后发 JSON 结果。"""
    async def event_generator():
        full_raw = []
        try:
            async for chunk in agent.analyze_stream(filename=filename, **agent_kwargs):
                full_raw.append(chunk)
                yield f"data: {json.dumps({'text': chunk}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.exception("流式分析失败")
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            return

        result = getattr(agent, "stream_result", {})
        session = db.get_session()
        try:
            record = AnalysisRecord(
                record_type=record_type,
                filename=filename or "",
                summary=result.get("summary", result.get("data_overview", "")),
                result_json=result,
            )
            session.add(record)
            session.commit()
            record_id = record.id
        except Exception as e:
            session.rollback()
            logger.exception("流式分析存库失败")
            record_id = None
        finally:
            session.close()

        done_payload = {
            'done': True, 'record_id': record_id, 'result': result,
            'filename': filename,
            'raw_text': raw_text[:6000] if raw_text else "",
        }
        if extra_done:
            done_payload.update(extra_done)
        yield f"data: {json.dumps(done_payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/analyze-doc-stream")
async def analyze_doc_stream(file: UploadFile = File(...)):
    """流式文档分析 — SSE。"""
    logger.info("收到流式文档分析请求: %s", file.filename)
    content = await file.read()
    try:
        text = parse_uploaded_file(content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _make_analysis_sse(doc_agent, "doc", file.filename or "", text=text, raw_text=text)


@app.post("/api/analyze-excel-stream")
async def analyze_excel_stream(
    file: UploadFile = File(...),
    user_question: str = Form(default=""),
):
    """流式表格分析 — SSE。"""
    logger.info("收到流式表格分析请求: %s", file.filename)
    content = await file.read()
    try:
        text = parse_uploaded_file(content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    df_data = parse_to_dataframe(content, file.filename or "")
    return _make_analysis_sse(
        excel_agent, "excel", file.filename or "",
        extra_done={"chart_data": df_data},
        text=text, user_question=user_question, raw_text=text,
    )


@app.post("/api/review-contract-stream")
async def review_contract_stream(file: UploadFile = File(...)):
    """流式合同审查 — SSE。"""
    logger.info("收到流式合同审查请求: %s", file.filename)
    content = await file.read()
    try:
        text = parse_uploaded_file(content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _make_analysis_sse(contract_agent, "contract", file.filename or "", text=text, raw_text=text)


# ---------- 追问/多轮对话 ----------

class FollowUpRequest(BaseModel):
    filename: str = Field(default="")
    raw_text: str = Field(default="")
    analysis_result: str = Field(default="")
    user_question: str = Field(..., min_length=1)


@app.post("/api/followup-stream")
async def followup_stream(req: FollowUpRequest):
    """追问 — 基于已有分析结果回答后续问题，SSE 流式返回。"""
    logger.info("收到追问请求: %s", req.user_question[:50])

    async def event_generator():
        full_content = []
        try:
            async for chunk in followup_agent.answer_stream(
                filename=req.filename,
                raw_text=req.raw_text,
                analysis_result=req.analysis_result,
                user_question=req.user_question,
            ):
                full_content.append(chunk)
                yield f"data: {json.dumps({'text': chunk}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.exception("追问失败")
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            return
        yield f"data: {json.dumps({'done': True}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------- 文档对比 ----------

@app.post("/api/compare-docs-stream")
async def compare_docs_stream(
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...),
):
    """对比两份文档 — SSE 流式返回。"""
    logger.info("收到文档对比请求: %s vs %s", file_a.filename, file_b.filename)
    content_a = await file_a.read()
    content_b = await file_b.read()
    try:
        text_a = parse_uploaded_file(content_a, file_a.filename)
        text_b = parse_uploaded_file(content_b, file_b.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    async def event_generator():
        full_raw = []
        try:
            async for chunk in compare_agent.compare_stream(
                filename_a=file_a.filename, filename_b=file_b.filename,
                text_a=text_a, text_b=text_b,
            ):
                full_raw.append(chunk)
                yield f"data: {json.dumps({'text': chunk}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.exception("文档对比失败")
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            return

        result = getattr(compare_agent, "stream_result", {})
        session = db.get_session()
        try:
            record = AnalysisRecord(
                record_type="compare",
                filename=f"{file_a.filename} vs {file_b.filename}",
                summary=result.get("summary", ""),
                result_json=result,
            )
            session.add(record)
            session.commit()
            record_id = record.id
        except Exception as e:
            session.rollback()
            logger.exception("对比结果存库失败")
            record_id = None
        finally:
            session.close()

        yield f"data: {json.dumps({'done': True, 'record_id': record_id, 'result': result}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------- 智能写作 ----------

@app.post("/api/write")
async def write_document(req: WriteRequest):
    """根据模板和要点生成文档。"""
    logger.info("收到写作请求: %s", req.template_name)
    try:
        content = await writing_agent.generate(
            template_name=req.template_name,
            user_input=req.user_input,
            system_prompt_extra=req.system_prompt_extra,
        )
    except Exception as e:
        logger.exception("写作失败", exc_info=True)
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")

    session = db.get_session()
    try:
        record = WritingRecord(
            template_name=req.template_name,
            user_input=req.user_input,
            generated_content=content,
        )
        session.add(record)
        session.commit()
        record_id = record.id
    except Exception as e:
        session.rollback()
        logger.exception("数据库保存失败", exc_info=True)
        raise HTTPException(status_code=500, detail=f"保存失败: {str(e)}")
    finally:
        session.close()

    return {"record_id": record_id, "content": content}


# ---------- 流式写作 ----------

@app.post("/api/write-stream")
async def write_document_stream(req: WriteRequest):
    """流式生成文档 — SSE 逐块返回文本。"""
    logger.info("收到流式写作请求: %s", req.template_name)

    async def event_generator():
        full_content = []
        try:
            async for chunk in writing_agent.generate_stream(
                template_name=req.template_name,
                user_input=req.user_input,
                system_prompt_extra=req.system_prompt_extra,
            ):
                full_content.append(chunk)
                yield f"data: {json.dumps({'text': chunk}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.exception("流式写作失败")
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            return

        # 写入完成后存库
        content = "".join(full_content)
        session = db.get_session()
        try:
            record = WritingRecord(
                template_name=req.template_name,
                user_input=req.user_input,
                generated_content=content,
            )
            session.add(record)
            session.commit()
            record_id = record.id
        except Exception as e:
            session.rollback()
            logger.exception("流式写作存库失败")
            record_id = None
        finally:
            session.close()

        yield f"data: {json.dumps({'done': True, 'record_id': record_id}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------- 合同审查 ----------

@app.post("/api/review-contract")
async def review_contract(file: UploadFile = File(...)):
    """上传合同 → 解析 → AI 逐条审查 → 返回风险报告。"""
    logger.info("收到合同审查请求: %s", file.filename)
    content = await file.read()
    try:
        text = parse_uploaded_file(content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        result = await contract_agent.review(filename=file.filename, text=text)
    except Exception as e:
        logger.exception("合同审查失败", exc_info=True)
        raise HTTPException(status_code=500, detail=f"审查失败: {str(e)}")

    session = db.get_session()
    try:
        record = AnalysisRecord(
            record_type="contract",
            filename=file.filename or "",
            summary=result.get("summary", ""),
            result_json=result,
        )
        session.add(record)
        session.commit()
        record_id = record.id
    except Exception as e:
        session.rollback()
        logger.exception("数据库保存失败", exc_info=True)
        raise HTTPException(status_code=500, detail=f"保存失败: {str(e)}")
    finally:
        session.close()

    return {"record_id": record_id, "result": result, "raw_text_preview": text[:500]}


# ---------- 历史记录 ----------

@app.get("/api/records")
async def list_records(
    record_type: str = Query(default=None),
    keyword: str = Query(default=None, description="搜索关键词"),
    limit: int = Query(default=50, ge=1, le=200),
):
    """查询分析/写作历史记录，支持关键词搜索。"""
    session = db.get_session()
    try:
        query = session.query(AnalysisRecord)
        if record_type:
            query = query.filter(AnalysisRecord.record_type == record_type)
        if keyword:
            like_pattern = f"%{keyword}%"
            query = query.filter(
                (AnalysisRecord.filename.like(like_pattern))
                | (AnalysisRecord.summary.like(like_pattern))
            )
        analysis = query.order_by(AnalysisRecord.id.desc()).limit(limit).all()

        w_query = session.query(WritingRecord)
        if keyword:
            like_pattern = f"%{keyword}%"
            w_query = w_query.filter(
                (WritingRecord.template_name.like(like_pattern))
                | (WritingRecord.generated_content.like(like_pattern))
                | (WritingRecord.user_input.like(like_pattern))
            )
        writing = w_query.order_by(WritingRecord.id.desc()).limit(limit).all()

        result = {
            "analysis": [
                {
                    "id": r.id,
                    "type": r.record_type,
                    "filename": r.filename,
                    "summary": (r.summary or "")[:100],
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in analysis
            ],
            "writing": [
                {
                    "id": r.id,
                    "template": r.template_name,
                    "preview": (r.generated_content or "")[:80],
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in writing
            ],
        }
        return result
    finally:
        session.close()


@app.get("/api/records/{record_id}")
async def get_record_detail(record_id: int, record_type: str = Query(default="analysis")):
    """获取单条记录详情。"""
    session = db.get_session()
    try:
        if record_type == "writing":
            r = session.query(WritingRecord).filter(WritingRecord.id == record_id).first()
            if not r:
                raise HTTPException(404, "记录不存在")
            return {
                "id": r.id,
                "template": r.template_name,
                "user_input": r.user_input,
                "content": r.generated_content,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
        else:
            r = session.query(AnalysisRecord).filter(AnalysisRecord.id == record_id).first()
            if not r:
                raise HTTPException(404, "记录不存在")
            return {
                "id": r.id,
                "type": r.record_type,
                "filename": r.filename,
                "result": r.result_json,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
    finally:
        session.close()


@app.delete("/api/records/{record_id}")
async def delete_record(record_id: int, record_type: str = Query(default="analysis")):
    """删除一条历史记录。"""
    session = db.get_session()
    try:
        if record_type == "writing":
            r = session.query(WritingRecord).filter(WritingRecord.id == record_id).first()
        else:
            r = session.query(AnalysisRecord).filter(AnalysisRecord.id == record_id).first()

        if not r:
            raise HTTPException(404, "记录不存在")

        session.delete(r)
        session.commit()
        return {"deleted": True, "id": record_id}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(500, f"删除失败: {e}")
    finally:
        session.close()


# ---------- 导出 ----------

@app.post("/api/export-docx")
async def export_docx(record_id: int = Query(...), record_type: str = Query(...)):
    """将分析/写作结果导出为 Word 文档。"""
    from docx import Document
    from docx.shared import Pt
    from io import BytesIO

    session = db.get_session()
    try:
        doc = Document()

        if record_type == "writing":
            r = session.query(WritingRecord).filter(WritingRecord.id == record_id).first()
            if not r:
                raise HTTPException(404, "记录不存在")
            doc.add_heading(r.template_name, level=0)
            for para in (r.generated_content or "").split("\n"):
                if para.strip():
                    p = doc.add_paragraph(para.strip())
        else:
            r = session.query(AnalysisRecord).filter(AnalysisRecord.id == record_id).first()
            if not r:
                raise HTTPException(404, "记录不存在")

            type_labels = {"doc": "文档分析报告", "excel": "数据分析报告", "contract": "合同审查报告"}
            doc.add_heading(type_labels.get(r.record_type, "分析报告"), level=0)
            doc.add_paragraph(f"文件：{r.filename}")
            doc.add_paragraph("")

            result = r.result_json or {}

            if r.record_type == "contract":
                doc.add_heading("整体评估", level=1)
                doc.add_paragraph(f"风险等级：{result.get('overall_risk', '未知')}")
                doc.add_paragraph(f"风险评分：{result.get('risk_score', 'N/A')}/100")
                doc.add_paragraph(result.get("summary", ""))
                doc.add_heading("条款审查", level=1)
                for c in result.get("clauses", []):
                    doc.add_paragraph(
                        f"{c.get('risk_level', '')} {c.get('clause_name', '')}",
                        style="List Bullet"
                    )
                    if c.get("issue"):
                        doc.add_paragraph(f"  问题：{c['issue']}")
                    if c.get("suggestion"):
                        doc.add_paragraph(f"  建议：{c['suggestion']}")
                if result.get("missing_items"):
                    doc.add_heading("缺失条款", level=1)
                    for m in result["missing_items"]:
                        doc.add_paragraph(m, style="List Bullet")

            elif r.record_type == "excel":
                doc.add_heading("数据概况", level=1)
                doc.add_paragraph(result.get("data_overview", ""))
                doc.add_heading("关键指标", level=1)
                for m in result.get("key_metrics", []):
                    doc.add_paragraph(f"{m.get('name', '')}: {m.get('value', '')} ({m.get('trend', '')})", style="List Bullet")
                doc.add_heading("趋势分析", level=1)
                for t in result.get("trends", []):
                    doc.add_paragraph(t, style="List Bullet")
                doc.add_heading("洞察与建议", level=1)
                for s in result.get("insights", []) + result.get("suggestions", []):
                    doc.add_paragraph(s, style="List Bullet")

            else:  # doc
                doc.add_heading("文档摘要", level=1)
                doc.add_paragraph(result.get("summary", ""))
                doc.add_heading("关键信息", level=1)
                for kp in result.get("key_points", []):
                    doc.add_paragraph(kp, style="List Bullet")
                doc.add_heading("待办事项", level=1)
                for a in result.get("action_items", []):
                    doc.add_paragraph(a, style="List Bullet")
                if result.get("suggestions"):
                    doc.add_heading("建议", level=1)
                    for s in result["suggestions"]:
                        doc.add_paragraph(s, style="List Bullet")

        buf = BytesIO()
        doc.save(buf)
        buf.seek(0)
        return Response(
            content=buf.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="report.docx"'},
        )
    finally:
        session.close()


@app.post("/api/export-pdf")
async def export_pdf(record_id: int = Query(...), record_type: str = Query(...)):
    """将分析/写作结果导出为 PDF 文档。"""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from io import BytesIO

    # 注册中文字体
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))

    session = db.get_session()
    try:
        buf = BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4,
                                leftMargin=2 * cm, rightMargin=2 * cm,
                                topMargin=2 * cm, bottomMargin=2 * cm)

        styles = getSampleStyleSheet()
        # 自定义中文样式
        title_style = ParagraphStyle("CNTitle", parent=styles["Title"],
                                      fontName="STSong-Light", fontSize=18, leading=24)
        heading_style = ParagraphStyle("CNHeading", parent=styles["Heading1"],
                                        fontName="STSong-Light", fontSize=14, leading=18,
                                        spaceAfter=8)
        body_style = ParagraphStyle("CNBody", parent=styles["Normal"],
                                     fontName="STSong-Light", fontSize=11, leading=16)
        bullet_style = ParagraphStyle("CNBullet", parent=body_style,
                                       leftIndent=20, bulletIndent=10)

        story = []

        def add_heading(text):
            story.append(Paragraph(text, heading_style))
            story.append(Spacer(1, 6))

        def add_para(text):
            story.append(Paragraph(text.replace("\n", "<br/>"), body_style))
            story.append(Spacer(1, 4))

        def add_bullet(text):
            story.append(Paragraph(f"• {text}", bullet_style))
            story.append(Spacer(1, 2))

        if record_type == "writing":
            r = session.query(WritingRecord).filter(WritingRecord.id == record_id).first()
            if not r:
                raise HTTPException(404, "记录不存在")
            story.append(Paragraph(r.template_name, title_style))
            story.append(Spacer(1, 12))
            for para in (r.generated_content or "").split("\n"):
                if para.strip():
                    add_para(para.strip())
        else:
            r = session.query(AnalysisRecord).filter(AnalysisRecord.id == record_id).first()
            if not r:
                raise HTTPException(404, "记录不存在")

            type_labels = {"doc": "文档分析报告", "excel": "数据分析报告", "contract": "合同审查报告"}
            story.append(Paragraph(type_labels.get(r.record_type, "分析报告"), title_style))
            story.append(Spacer(1, 8))
            add_para(f"文件：{r.filename}")

            result = r.result_json or {}

            if r.record_type == "contract":
                add_heading("整体评估")
                add_para(f"风险等级：{result.get('overall_risk', '未知')}")
                add_para(f"风险评分：{result.get('risk_score', 'N/A')}/100")
                add_para(result.get("summary", ""))
                add_heading("条款审查")
                for c in result.get("clauses", []):
                    add_bullet(f"{c.get('risk_level', '')} {c.get('clause_name', '')}")
                    if c.get("issue"):
                        add_para(f"  问题：{c['issue']}")
                    if c.get("suggestion"):
                        add_para(f"  建议：{c['suggestion']}")
                if result.get("missing_items"):
                    add_heading("缺失条款")
                    for m in result["missing_items"]:
                        add_bullet(m)

            elif r.record_type == "excel":
                add_heading("数据概况")
                add_para(result.get("data_overview", ""))
                add_heading("关键指标")
                for m in result.get("key_metrics", []):
                    add_bullet(f"{m.get('name', '')}: {m.get('value', '')} ({m.get('trend', '')})")
                add_heading("趋势分析")
                for t in result.get("trends", []):
                    add_bullet(t)
                add_heading("洞察与建议")
                for s in result.get("insights", []) + result.get("suggestions", []):
                    add_bullet(s)

            else:  # doc
                add_heading("文档摘要")
                add_para(result.get("summary", ""))
                add_heading("关键信息")
                for kp in result.get("key_points", []):
                    add_bullet(kp)
                add_heading("待办事项")
                for a in result.get("action_items", []):
                    add_bullet(a)
                if result.get("suggestions"):
                    add_heading("建议")
                    for s in result["suggestions"]:
                        add_bullet(s)

        doc.build(story)
        buf.seek(0)
        return Response(
            content=buf.getvalue(),
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="report.pdf"'},
        )
    finally:
        session.close()


@app.post("/api/preview-file")
async def preview_file(file: UploadFile = File(...)):
    """上传文件后返回解析出的文本预览（不做 AI 分析）。"""
    content = await file.read()
    try:
        text = parse_uploaded_file(content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {
        "filename": file.filename,
        "text": text[:5000],
        "total_chars": len(text),
        "truncated": len(text) > 5000,
    }


@app.post("/api/batch-analyze")
async def batch_analyze(files: list[UploadFile] = File(...)):
    """批量分析多个文件（文档类型），逐个处理并返回汇总结果。"""
    logger.info("收到批量分析请求，共 %d 个文件", len(files))
    results = []
    for f in files:
        content = await f.read()
        try:
            text = parse_uploaded_file(content, f.filename)
        except ValueError as e:
            results.append({"filename": f.filename, "error": str(e)})
            continue

        try:
            result = await doc_agent.analyze(filename=f.filename, text=text)
            session = db.get_session()
            try:
                record = AnalysisRecord(
                    record_type="doc", filename=f.filename or "",
                    summary=result.get("summary", ""), result_json=result,
                )
                session.add(record)
                session.commit()
                record_id = record.id
            except Exception:
                session.rollback()
                record_id = None
            finally:
                session.close()

            results.append({
                "filename": f.filename,
                "record_id": record_id,
                "result": result,
            })
        except Exception as e:
            logger.exception("批量分析失败: %s", f.filename)
            results.append({"filename": f.filename, "error": str(e)})

    # 汇总
    success = [r for r in results if "error" not in r]
    failed = [r for r in results if "error" in r]
    return {
        "total": len(files),
        "success": len(success),
        "failed": len(failed),
        "results": results,
    }


# ---------- 自定义写作模板 ----------

class TemplateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="")
    fields: list[str] = Field(default_factory=list)
    system_prompt_extra: str = Field(default="")


@app.get("/api/templates")
async def list_templates():
    """返回内置模板 + 用户自定义模板。"""
    from config import WRITING_TEMPLATES
    built_in = [
        {"id": None, "name": name, "description": tpl["description"],
         "fields": tpl["fields"], "example": tpl["example"], "built_in": True}
        for name, tpl in WRITING_TEMPLATES.items()
    ]
    session = db.get_session()
    try:
        customs = session.query(CustomTemplate).order_by(CustomTemplate.id.desc()).all()
        custom_list = [
            {"id": r.id, "name": r.name, "description": r.description,
             "fields": r.fields or [], "example": "", "built_in": False,
             "system_prompt_extra": r.system_prompt_extra or ""}
            for r in customs
        ]
        return {"templates": built_in + custom_list}
    finally:
        session.close()


@app.post("/api/templates")
async def create_template(req: TemplateRequest):
    """创建自定义写作模板。"""
    session = db.get_session()
    try:
        existing = session.query(CustomTemplate).filter(CustomTemplate.name == req.name).first()
        if existing:
            raise HTTPException(400, f"模板「{req.name}」已存在")
        tpl = CustomTemplate(
            name=req.name,
            description=req.description,
            fields=req.fields,
            system_prompt_extra=req.system_prompt_extra,
        )
        session.add(tpl)
        session.commit()
        return {"id": tpl.id, "name": tpl.name}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(500, f"创建失败: {e}")
    finally:
        session.close()


@app.delete("/api/templates/{template_id}")
async def delete_template(template_id: int):
    """删除自定义模板。"""
    session = db.get_session()
    try:
        tpl = session.query(CustomTemplate).filter(CustomTemplate.id == template_id).first()
        if not tpl:
            raise HTTPException(404, "模板不存在")
        session.delete(tpl)
        session.commit()
        return {"deleted": True}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(500, f"删除失败: {e}")
    finally:
        session.close()


@app.get("/api/stats")
async def get_stats():
    """返回仪表盘统计数据。"""
    from datetime import datetime, timedelta
    from sqlalchemy import func

    session = db.get_session()
    try:
        # 总数统计
        doc_count = session.query(func.count(AnalysisRecord.id)).filter(AnalysisRecord.record_type == "doc").scalar() or 0
        excel_count = session.query(func.count(AnalysisRecord.id)).filter(AnalysisRecord.record_type == "excel").scalar() or 0
        contract_count = session.query(func.count(AnalysisRecord.id)).filter(AnalysisRecord.record_type == "contract").scalar() or 0
        writing_count = session.query(func.count(WritingRecord.id)).scalar() or 0

        # 最近 7 天每日统计
        daily_stats = []
        for i in range(6, -1, -1):
            day = datetime.utcnow().date() - timedelta(days=i)
            day_start = datetime.combine(day, datetime.min.time())
            day_end = datetime.combine(day, datetime.max.time())
            a_count = session.query(func.count(AnalysisRecord.id)).filter(
                AnalysisRecord.created_at.between(day_start, day_end)
            ).scalar() or 0
            w_count = session.query(func.count(WritingRecord.id)).filter(
                WritingRecord.created_at.between(day_start, day_end)
            ).scalar() or 0
            daily_stats.append({
                "date": day.strftime("%m-%d"),
                "analysis": a_count,
                "writing": w_count,
            })

        # 最近 5 条记录
        recent_analysis = session.query(AnalysisRecord).order_by(AnalysisRecord.id.desc()).limit(5).all()
        recent_writing = session.query(WritingRecord).order_by(WritingRecord.id.desc()).limit(5).all()

        recent = []
        for r in recent_analysis:
            recent.append({
                "type": r.record_type,
                "filename": r.filename,
                "summary": (r.summary or "")[:50],
                "created_at": r.created_at.strftime("%m-%d %H:%M") if r.created_at else "",
            })
        for r in recent_writing:
            recent.append({
                "type": "writing",
                "filename": r.template_name,
                "summary": (r.generated_content or "")[:50],
                "created_at": r.created_at.strftime("%m-%d %H:%M") if r.created_at else "",
            })
        # 按时间排序取最新 5 条
        recent.sort(key=lambda x: x["created_at"], reverse=True)
        recent = recent[:5]

        return {
            "totals": {
                "doc": doc_count,
                "excel": excel_count,
                "contract": contract_count,
                "writing": writing_count,
                "total": doc_count + excel_count + contract_count + writing_count,
            },
            "daily": daily_stats,
            "recent": recent,
        }
    finally:
        session.close()


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "OfficeAI", "version": "3.0.0"}


if __name__ == "__main__":
    import uvicorn
    from config import API_PORT
    uvicorn.run("main:app", host="0.0.0.0", port=API_PORT, reload=True)
