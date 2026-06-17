"""Streamlit 前端 — OfficeAI 智能办公助手"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import json
import streamlit as st
import requests
from datetime import datetime
from config import API_PORT, WRITING_TEMPLATES, CONTRACT_REVIEW_POINTS

API_BASE = f"http://localhost:{API_PORT}"

st.set_page_config(
    page_title="OfficeAI — 智能办公助手",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ======================== 样式 ========================
st.markdown("""
<style>
    /* 全局字体和间距 */
    .stApp {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }

    /* 头部样式 */
    .main-header { text-align: center; padding: 1.5rem 0 0.5rem 0; }
    .main-header h1 {
        font-size: 2.4rem;
        background: linear-gradient(135deg, #1a73e8 0%, #7c3aed 50%, #0d47a1 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: 2px;
    }
    .main-header p { color: #888; font-size: 1.1rem; margin-top: 0.3rem; }

    /* 模块卡片 */
    .module-card {
        background: linear-gradient(135deg, #667eea08, #764ba208);
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        border-left: 4px solid #7c3aed;
        backdrop-filter: blur(10px);
        transition: transform 0.2s;
    }
    .module-card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.08); }

    /* 风险标签 */
    .risk-high { background: #f8d7da; color: #721c24; padding: 4px 14px; border-radius: 20px; font-weight: 600; }
    .risk-mid  { background: #fff3cd; color: #856404; padding: 4px 14px; border-radius: 20px; font-weight: 600; }
    .risk-low  { background: #d4edda; color: #155724; padding: 4px 14px; border-radius: 20px; font-weight: 600; }

    /* 侧边栏美化 */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #f8f9ff 0%, #ffffff 100%);
    }
    [data-testid="stSidebar"] .stRadio > div > label {
        padding: 8px 12px;
        border-radius: 8px;
        margin: 2px 0;
    }

    /* 按钮美化 */
    .stButton > button {
        border-radius: 10px;
        font-weight: 600;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(26, 115, 232, 0.3);
    }

    /* 指标卡片 */
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #f8f9ff, #ffffff);
        border-radius: 12px;
        padding: 12px;
        border: 1px solid #e8eaf6;
    }

    /* 状态标签 */
    .status-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .status-badge-active { background: #d4edda; color: #155724; }

    /* 隐藏 Streamlit 默认元素 */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ======================== 工具函数 ========================

def api_post_files(path: str, files: dict = None, data: dict = None):
    try:
        resp = requests.post(f"{API_BASE}{path}", files=files, data=data, timeout=300)
        resp.raise_for_status()
        return resp.json()
    except requests.ConnectionError:
        st.error("⚠️ 无法连接后端，请确保 `py -3 run.py` 已启动")
        return None
    except requests.HTTPError as e:
        try:
            detail = e.response.json().get("detail", "")
        except Exception:
            detail = str(e)
        st.error(f"请求失败: {detail}")
        return None
    except Exception as e:
        st.error(f"请求失败: {e}")
        return None


def api_post_json(path: str, data: dict = None):
    try:
        resp = requests.post(f"{API_BASE}{path}", json=data, timeout=300)
        resp.raise_for_status()
        return resp.json()
    except requests.ConnectionError:
        st.error("⚠️ 无法连接后端，请确保 `py -3 run.py` 已启动")
        return None
    except requests.HTTPError as e:
        try:
            detail = e.response.json().get("detail", "")
        except Exception:
            detail = str(e)
        st.error(f"请求失败: {detail}")
        return None
    except Exception as e:
        st.error(f"请求失败: {e}")
        return None


def api_get(path: str, params: dict = None):
    try:
        resp = requests.get(f"{API_BASE}{path}", params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


def api_post_stream(path: str, data: dict = None, result_meta: dict = None,
                    files: dict = None):
    """POST SSE 流式请求，yield 文本片段供 st.write_stream() 使用。

    result_meta: 可选 dict，流结束后会写入 record_id / result 等元数据。
    files: 可选文件上传 dict（用于分析类接口）。
    """
    if files:
        resp = requests.post(
            f"{API_BASE}{path}", files=files, data=data, timeout=600, stream=True
        )
    else:
        resp = requests.post(
            f"{API_BASE}{path}", json=data, timeout=600, stream=True
        )
    resp.raise_for_status()
    for line in resp.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data: "):
            continue
        payload = line[6:]
        try:
            obj = json.loads(payload)
            if "error" in obj:
                raise RuntimeError(obj["error"])
            if obj.get("done"):
                if result_meta is not None:
                    result_meta["record_id"] = obj.get("record_id")
                    result_meta["result"] = obj.get("result")
                    result_meta["filename"] = obj.get("filename", "")
                    result_meta["raw_text"] = obj.get("raw_text", "")
                    if "chart_data" in obj:
                        result_meta["chart_data"] = obj["chart_data"]
                return
            text = obj.get("text", "")
            if text:
                yield text
        except json.JSONDecodeError:
            continue


def download_docx(record_id: int, record_type: str, label: str):
    """下载导出的 Word 文档。"""
    try:
        resp = requests.post(
            f"{API_BASE}/api/export-docx",
            params={"record_id": record_id, "record_type": record_type},
            timeout=60,
        )
        resp.raise_for_status()
        st.download_button(
            f"📄 {label}",
            data=resp.content,
            file_name=f"{label}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            key=f"dl_{record_id}_{record_type}",
        )
    except Exception as e:
        st.error(f"导出失败: {e}")


def download_pdf(record_id: int, record_type: str, label: str):
    """下载导出的 PDF 文档。"""
    try:
        resp = requests.post(
            f"{API_BASE}/api/export-pdf",
            params={"record_id": record_id, "record_type": record_type},
            timeout=60,
        )
        resp.raise_for_status()
        st.download_button(
            f"📕 {label} (PDF)",
            data=resp.content,
            file_name=f"{label}.pdf",
            mime="application/pdf",
            key=f"dl_pdf_{record_id}_{record_type}",
        )
    except Exception as e:
        st.error(f"PDF 导出失败: {e}")


def export_buttons(record_id: int, record_type: str, label: str):
    """并排显示 Word 和 PDF 导出按钮。"""
    col1, col2 = st.columns(2)
    with col1:
        download_docx(record_id, record_type, label)
    with col2:
        download_pdf(record_id, record_type, label)


def show_file_preview(uploaded_file, key_prefix: str) -> bool:
    """展示文件预览。返回 True 表示用户确认继续分析。"""
    cache_key = f"{key_prefix}_preview"
    confirmed_key = f"{key_prefix}_confirmed"
    fname_key = f"{key_prefix}_fname"

    # 文件切换时清除旧状态
    current_name = uploaded_file.name
    if st.session_state.get(fname_key) != current_name:
        st.session_state.pop(cache_key, None)
        st.session_state.pop(confirmed_key, None)
        st.session_state[fname_key] = current_name

    # 已经确认过，直接返回
    if st.session_state.get(confirmed_key):
        return True

    # 点击预览按钮
    if st.button("👁️ 预览文件内容", key=f"preview_{key_prefix}"):
        with st.spinner("解析文件中..."):
            resp = requests.post(
                f"{API_BASE}/api/preview-file",
                files={"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)},
                timeout=30,
            )
        if resp.status_code == 200:
            st.session_state[cache_key] = resp.json()
        else:
            st.error(f"文件解析失败: {resp.text[:200]}")
            return False

    # 显示预览
    if cache_key in st.session_state:
        preview = st.session_state[cache_key]
        st.markdown(f"**文件**: {preview['filename']} · **{preview['total_chars']} 字符**")
        with st.expander("📄 解析内容预览", expanded=True):
            st.text(preview["text"][:2000])
            if preview["truncated"]:
                st.caption(f"...（共 {preview['total_chars']} 字符，仅显示前 2000 字）")
        if st.button("✅ 确认无误，开始分析", key=f"confirm_{key_prefix}", type="primary"):
            st.session_state[confirmed_key] = True
            st.rerun()
        return False

    return False


def show_followup_chat(context_key: str, filename: str, raw_text: str, analysis_result: str):
    """分析完成后展示追问对话框。"""
    st.markdown("---")
    st.subheader("💬 继续提问")
    st.caption("基于以上分析结果，你可以继续向 AI 提问")

    history_key = f"{context_key}_chat_history"
    if history_key not in st.session_state:
        st.session_state[history_key] = []

    # 显示历史对话
    for msg in st.session_state[history_key]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # 用户输入
    if question := st.chat_input("输入你的问题...", key=f"chat_input_{context_key}"):
        # 显示用户消息
        st.session_state[history_key].append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        # AI 流式回答
        with st.chat_message("assistant"):
            try:
                answer = st.write_stream(
                    api_post_stream("/api/followup-stream", {
                        "filename": filename,
                        "raw_text": raw_text[:6000],
                        "analysis_result": json.dumps(analysis_result, ensure_ascii=False)[:3000]
                            if isinstance(analysis_result, dict) else str(analysis_result)[:3000],
                        "user_question": question,
                    })
                )
                st.session_state[history_key].append({"role": "assistant", "content": answer})
            except Exception as e:
                st.error(f"回答失败: {e}")


# ======================== 页面头部 ========================

st.markdown("""
<div class="main-header">
    <h1>🏢 OfficeAI</h1>
    <p>智能办公助手 · 文档分析 · 表格洞察 · 智能写作 · 合同审查 · 文档对比</p>
    <p style="font-size:0.8rem; color:#aaa;">v3.0 · 多智能体协作 · 流式输出 · 数据可视化</p>
</div>
""", unsafe_allow_html=True)

# ======================== 侧边栏：模式选择 ========================

# 处理仪表盘快捷入口跳转
if "_quick_mode" in st.session_state:
    quick = st.session_state.pop("_quick_mode")
    st.session_state["_mode"] = quick

with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding:10px 0 5px 0;">
        <span style="font-size:1.5rem;">🏢</span><br>
        <span style="font-size:1.1rem; font-weight:700; color:#1a73e8;">OfficeAI</span><br>
        <span style="font-size:0.75rem; color:#999;">v3.0 · 智能办公助手</span>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("## 🎯 功能模块")
    mode_options = ["🏠 仪表盘", "📄 文档分析", "📊 表格分析", "✍️ 智能写作", "🔍 合同审查", "🔀 文档对比", "📦 批量处理", "📜 历史记录", "⚙️ 模板管理"]
    default_idx = 0
    if "_mode" in st.session_state:
        saved = st.session_state.pop("_mode")
        if saved in mode_options:
            default_idx = mode_options.index(saved)
    mode = st.radio(
        "选择功能",
        mode_options,
        index=default_idx,
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.markdown("### 💡 使用提示")
    if "文档" in mode:
        st.info("支持 PDF、Word、TXT 格式，AI 自动提取摘要、关键信息和待办事项")
    elif "表格" in mode:
        st.info("支持 Excel、CSV 格式，AI 分析趋势、异常并给出建议")
    elif "写作" in mode:
        st.info("选择模板类型，输入写作要点，AI 自动生成规范文档")
    elif "合同" in mode:
        st.info("上传合同文件，AI 逐条审查风险条款并给出修改建议")
    elif "历史" in mode:
        st.info("查看历史分析和写作记录，支持导出 Word")

    st.markdown("---")
    st.caption("🏢 OfficeAI v3.0 · 智能办公助手")


# ======================== 仪表盘 ========================

if mode == "🏠 仪表盘":
    stats = api_get("/api/stats")

    if stats:
        totals = stats.get("totals", {})
        daily = stats.get("daily", [])
        recent = stats.get("recent", [])

        # 顶部统计卡片
        st.markdown("### 📊 使用概览")
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("📄 文档分析", totals.get("doc", 0))
        with col2:
            st.metric("📊 表格分析", totals.get("excel", 0))
        with col3:
            st.metric("🔍 合同审查", totals.get("contract", 0))
        with col4:
            st.metric("✍️ 智能写作", totals.get("writing", 0))
        with col5:
            st.metric("📋 总计", totals.get("total", 0))

        # 趋势图
        if daily:
            import pandas as pd
            st.markdown("### 📈 最近 7 天使用趋势")
            df = pd.DataFrame(daily)
            df = df.set_index("date")
            st.bar_chart(df)

        # 最近记录 + 快捷入口
        col_left, col_right = st.columns([2, 1])

        with col_left:
            st.markdown("### 🕐 最近操作")
            if recent:
                for r in recent:
                    icons = {"doc": "📄", "excel": "📊", "contract": "🔍", "writing": "✍️"}
                    icon = icons.get(r["type"], "📋")
                    st.markdown(f"{icon} **{r['filename']}** — {r['summary']}  `{r['created_at']}`")
            else:
                st.info("暂无操作记录，试试左侧功能模块吧！")

        with col_right:
            st.markdown("### ⚡ 快捷入口")
            st.markdown("点击快速跳转：")
            if st.button("📄 分析文档", use_container_width=True):
                st.session_state["_quick_mode"] = "📄 文档分析"
                st.rerun()
            if st.button("📊 分析表格", use_container_width=True):
                st.session_state["_quick_mode"] = "📊 表格分析"
                st.rerun()
            if st.button("✍️ AI写作", use_container_width=True):
                st.session_state["_quick_mode"] = "✍️ 智能写作"
                st.rerun()
            if st.button("🔍 审查合同", use_container_width=True):
                st.session_state["_quick_mode"] = "🔍 合同审查"
                st.rerun()
    else:
        st.info("📊 暂无统计数据，开始使用后这里会展示你的使用情况！")
        st.markdown("### ⚡ 快速开始")
        st.markdown("从左侧选择一个功能模块开始体验 👈")


# ======================== 模块 1: 文档分析 ========================

if mode == "📄 文档分析":
    st.subheader("📄 文档智能分析")
    st.markdown("上传文档，AI 自动提取 **摘要、关键信息、实体、待办事项**")

    uploaded = st.file_uploader(
        "选择文档文件",
        type=["pdf", "docx", "txt"],
        key="doc_upload",
        help="支持 PDF、Word、TXT 格式",
    )

    # 文件预览
    if uploaded:
        if not show_file_preview(uploaded, "doc"):
            st.stop()

    if uploaded and st.button("🔬 开始分析", type="primary", key="analyze_doc"):
        # 流式展示 AI 分析过程
        with st.status("🤖 文档分析 Agent 正在阅读和分析...", expanded=True) as status:
            result_meta = {}
            try:
                st.write_stream(
                    api_post_stream(
                        "/api/analyze-doc-stream",
                        files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type)},
                        result_meta=result_meta,
                    )
                )
            except Exception as e:
                st.error(f"分析失败: {e}")
                st.stop()
            status.update(label="✅ 分析完成", state="complete", expanded=False)

        r = result_meta.get("result")
        if r:
            record_id = result_meta.get("record_id")
            st.session_state.last_doc_result = {"record_id": record_id, "result": r}

            # 摘要
            st.markdown("---")
            st.subheader("📋 分析报告")

            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**文档类型**: {r.get('doc_type', '未知')}")
                st.markdown(f"**标题/主旨**: {r.get('title', '未知')}")
            with col2:
                urgency = r.get("urgency", "低")
                colors = {"高": "🔴", "中": "🟡", "低": "🟢"}
                st.metric("紧急程度", f"{colors.get(urgency, '⚪')} {urgency}")

            st.markdown("### 📝 内容摘要")
            st.info(r.get("summary", "无"))

            # 关键信息
            key_points = r.get("key_points", [])
            if key_points:
                st.markdown("### 🔑 关键信息")
                for kp in key_points:
                    st.markdown(f"- {kp}")

            # 实体
            entities = r.get("entities", {})
            if any(entities.values()):
                st.markdown("### 🏷️ 实体识别")
                cols = st.columns(4)
                labels = {"people": "👤 人物", "dates": "📅 日期", "organizations": "🏛️ 机构", "numbers": "🔢 数据"}
                for i, (key, label) in enumerate(labels.items()):
                    items = entities.get(key, [])
                    if items:
                        cols[i].markdown(f"**{label}**")
                        for item in items:
                            cols[i].caption(item)

            # 待办
            actions = r.get("action_items", [])
            if actions:
                st.markdown("### ✅ 待办事项")
                for a in actions:
                    st.warning(a)

            # 建议
            suggestions = r.get("suggestions", [])
            if suggestions:
                st.markdown("### 💡 建议")
                for s in suggestions:
                    st.success(s)

            # 导出
            st.markdown("---")
            if record_id:
                export_buttons(record_id, "doc", "导出分析报告")

            # 追问
            show_followup_chat(
                "doc", result_meta.get("filename", ""),
                result_meta.get("raw_text", ""), r,
            )


# ======================== 模块 2: 表格分析 ========================

elif mode == "📊 表格分析":
    st.subheader("📊 表格智能分析")
    st.markdown("上传 Excel/CSV，AI 自动分析 **趋势、异常、关键指标** 并生成图文建议")

    uploaded = st.file_uploader(
        "选择表格文件",
        type=["xlsx", "xls", "csv"],
        key="excel_upload",
    )

    user_question = st.text_input(
        "💬 你想重点了解什么？（可选）",
        placeholder="例：哪个部门的费用增长最快？",
    )

    # 文件预览
    if uploaded:
        if not show_file_preview(uploaded, "excel"):
            st.stop()

    if uploaded and st.button("📊 开始分析", type="primary", key="analyze_excel"):
        with st.status("🤖 数据分析 Agent 正在处理数据...", expanded=True) as status:
            result_meta = {}
            try:
                st.write_stream(
                    api_post_stream(
                        "/api/analyze-excel-stream",
                        files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type)},
                        data={"user_question": user_question},
                        result_meta=result_meta,
                    )
                )
            except Exception as e:
                st.error(f"分析失败: {e}")
                st.stop()
            status.update(label="✅ 分析完成", state="complete", expanded=False)

        r = result_meta.get("result")
        if r:
            record_id = result_meta.get("record_id")
            chart_info = result_meta.get("chart_data")
            st.session_state.last_excel_result = {"record_id": record_id, "result": r, "chart_data": chart_info}

            st.markdown("---")
            st.subheader("📊 分析报告")

            # 数据概况
            st.markdown("### 📋 数据概况")
            st.info(r.get("data_overview", ""))

            # 关键指标
            metrics = r.get("key_metrics", [])
            if metrics:
                st.markdown("### 🔑 关键指标")
                cols = st.columns(min(len(metrics), 4))
                for i, m in enumerate(metrics[:4]):
                    with cols[i % 4]:
                        st.metric(
                            m.get("name", ""),
                            m.get("value", ""),
                            delta=m.get("trend", ""),
                        )

            # 趋势
            trends = r.get("trends", [])
            if trends:
                st.markdown("### 📈 趋势分析")
                for t in trends:
                    st.markdown(f"- {t}")

            # 异常
            anomalies = r.get("anomalies", [])
            if anomalies:
                st.markdown("### ⚠️ 异常发现")
                for a in anomalies:
                    st.warning(a)

            # 洞察
            insights = r.get("insights", [])
            if insights:
                st.markdown("### 💡 数据洞察")
                for ins in insights:
                    st.success(ins)

            # 建议
            suggestions = r.get("suggestions", [])
            if suggestions:
                st.markdown("### 🎯 行动建议")
                for s in suggestions:
                    st.markdown(f"- {s}")

            # 图表建议（文字）
            charts = r.get("suggested_charts", [])
            if charts:
                st.markdown("### 📊 推荐图表")
                for c in charts:
                    st.caption(f"📊 {c.get('type', '')} — 字段: {c.get('data_field', '')} — {c.get('reason', '')}")

            # ===== 实际图表渲染 =====
            if chart_info and chart_info.get("numeric_columns"):
                st.markdown("---")
                st.markdown("### 📈 数据可视化")

                import pandas as pd

                numeric_cols = chart_info["numeric_columns"]
                labels = chart_info.get("labels")
                chart_data = chart_info.get("chart_data", {})
                sample_data = chart_info.get("sample_data", [])

                # --- 数值列趋势 / 分布图 ---
                if chart_data:
                    # 构建 DataFrame 用于绑图
                    chart_df = pd.DataFrame(chart_data)
                    if labels and len(labels) == len(chart_df):
                        chart_df.index = labels[:len(chart_df)]

                    if len(numeric_cols) >= 2:
                        # 多列 → 折线图对比
                        st.markdown("#### 📉 数值趋势对比")
                        st.line_chart(chart_df)
                    elif len(numeric_cols) == 1:
                        col_name = numeric_cols[0]
                        if labels:
                            # 有分类标签 → 柱状图
                            st.markdown(f"#### 📊 {col_name} 分布")
                            st.bar_chart(chart_df)
                        else:
                            # 纯数值 → 折线图
                            st.markdown(f"#### 📉 {col_name} 趋势")
                            st.line_chart(chart_df)

                # --- 饼图：如果有分类列 + 数值列 ---
                categorical_cols = chart_info.get("categorical_columns", [])
                if categorical_cols and numeric_cols and sample_data:
                    st.markdown("#### 🥧 分类占比")
                    import matplotlib
                    matplotlib.use("Agg")
                    import matplotlib.pyplot as plt

                    # 取第一个分类列和第一个数值列
                    cat_col = categorical_cols[0]
                    num_col = numeric_cols[0]
                    try:
                        sample_df = pd.DataFrame(sample_data)
                        if cat_col in sample_df.columns and num_col in sample_df.columns:
                            pie_data = sample_df.groupby(cat_col)[num_col].sum().head(8)
                            if len(pie_data) > 0:
                                fig, ax = plt.subplots(figsize=(6, 4))
                                # 设置中文字体
                                plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
                                plt.rcParams["axes.unicode_minus"] = False
                                ax.pie(pie_data.values, labels=pie_data.index, autopct="%1.1f%%", startangle=90)
                                ax.set_title(f"{num_col} by {cat_col}")
                                st.pyplot(fig)
                                plt.close(fig)
                    except Exception as e:
                        logger.warning("饼图渲染失败: %s", e)

                # --- 原始数据预览 ---
                if sample_data:
                    with st.expander("📋 查看原始数据（前 50 行）", expanded=False):
                        st.dataframe(pd.DataFrame(sample_data))

            # 导出
            st.markdown("---")
            if record_id:
                export_buttons(record_id, "excel", "导出分析报告")

            # 追问
            show_followup_chat(
                "excel", result_meta.get("filename", ""),
                result_meta.get("raw_text", ""), r,
            )


# ======================== 模块 3: 智能写作 ========================

elif mode == "✍️ 智能写作":
    st.subheader("✍️ AI 智能写作")
    st.markdown("选择文档模板，输入要点，AI 自动生成规范文档")

    # 从 API 加载模板（内置 + 自定义）
    tpl_data = api_get("/api/templates")
    all_templates = tpl_data.get("templates", []) if tpl_data else []

    col1, col2 = st.columns([1, 2])

    with col1:
        template_names = [t["name"] for t in all_templates]
        selected_template = st.selectbox("📄 选择模板", template_names, index=0)
        tpl = next((t for t in all_templates if t["name"] == selected_template), {})
        st.caption(tpl.get("description", ""))
        if tpl.get("example"):
            st.markdown(f"**示例标题**: {tpl['example']}")
        if tpl.get("fields"):
            st.markdown("**所需信息**: " + "、".join(tpl["fields"]))

    with col2:
        user_input = st.text_area(
            "📝 写作要求与要点",
            height=200,
            placeholder=f"请描述你的写作需求，例如：\n\n"
                       f"发文单位：XX学院团委\n"
                       f"标题：关于举办XX活动的通知\n"
                       f"时间：2026年6月15日\n"
                       f"地点：学术报告厅\n"
                       f"内容要点：...",
        )

    if st.button("🚀 开始写作", type="primary", disabled=not user_input.strip()):
        st.markdown("---")
        st.subheader(f"📄 {selected_template}")

        # 自定义模板的额外指令
        extra_prompt = tpl.get("system_prompt_extra", "") if not tpl.get("built_in") else ""

        # 内联流式生成器
        def _stream():
            resp = requests.post(
                f"{API_BASE}/api/write-stream",
                json={"template_name": selected_template, "user_input": user_input,
                       "system_prompt_extra": extra_prompt},
                timeout=600,
                stream=True,
            )
            resp.raise_for_status()
            for line in resp.iter_lines(decode_unicode=True):
                if not line or not line.startswith("data: "):
                    continue
                payload = line[6:]
                try:
                    obj = json.loads(payload)
                    if "error" in obj:
                        raise RuntimeError(obj["error"])
                    if obj.get("done"):
                        _stream.record_id = obj.get("record_id")
                        return
                    text = obj.get("text", "")
                    if text:
                        yield text
                except json.JSONDecodeError:
                    continue

        _stream.record_id = None

        try:
            full_text = st.write_stream(_stream)
        except Exception as e:
            st.error(f"生成失败: {e}")
            st.stop()

        record_id = _stream.record_id

        if full_text:
            st.session_state.last_writing = full_text
            st.session_state.last_writing_id = record_id

        # 导出
        st.markdown("---")
        if record_id:
            export_buttons(record_id, "writing", f"{selected_template}")

    # 显示上次结果
    if "last_writing" in st.session_state:
        with st.expander("📄 上次生成结果", expanded=False):
            st.markdown(st.session_state.last_writing)


# ======================== 模块 4: 合同审查 ========================

elif mode == "🔍 合同审查":
    st.subheader("🔍 合同智能审查")
    st.markdown("上传合同文件，AI **逐条审查** 风险条款，标注问题并给出修改建议")

    uploaded = st.file_uploader(
        "选择合同文件",
        type=["pdf", "docx", "txt"],
        key="contract_upload",
    )

    # 文件预览
    if uploaded:
        if not show_file_preview(uploaded, "contract"):
            st.stop()

    if uploaded and st.button("🔍 开始审查", type="primary", key="review_contract"):
        with st.status("🤖 合同审查 Agent 正在逐条审查...", expanded=True) as status:
            result_meta = {}
            try:
                st.write_stream(
                    api_post_stream(
                        "/api/review-contract-stream",
                        files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type)},
                        result_meta=result_meta,
                    )
                )
            except Exception as e:
                st.error(f"审查失败: {e}")
                st.stop()
            status.update(label="✅ 审查完成", state="complete", expanded=False)

        r = result_meta.get("result")
        if r:
            record_id = result_meta.get("record_id")
            st.session_state.last_contract_result = {"record_id": record_id, "result": r}

            st.markdown("---")
            st.subheader("📋 合同审查报告")

            # 整体评估
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("合同类型", r.get("contract_type", "未知"))
            with col2:
                risk = r.get("overall_risk", "未知")
                colors = {"高": "🔴", "中": "🟡", "低": "🟢"}
                st.metric("整体风险", f"{colors.get(risk, '⚪')} {risk}")
            with col3:
                score = r.get("risk_score", 0)
                st.metric("风险评分", f"{score}/100")

            st.markdown(f"**审查结论**: {r.get('summary', '')}")

            # 签约方
            parties = r.get("parties", [])
            if parties:
                st.markdown("### 📝 签约方")
                for p in parties:
                    st.markdown(f"- **{p.get('role', '')}**: {p.get('name', '未明确')}")

            # 逐条审查
            clauses = r.get("clauses", [])
            if clauses:
                st.markdown("### 📑 逐条审查结果")
                for c in clauses:
                    risk_level = c.get("risk_level", "")
                    with st.expander(f"{risk_level} {c.get('clause_name', '条款')}", expanded="高" in risk_level):
                        st.markdown(f"**原文摘要**: {c.get('original_text', '')}")
                        if c.get("issue"):
                            st.warning(f"⚠️ **问题**: {c['issue']}")
                        if c.get("suggestion"):
                            st.success(f"✅ **建议**: {c['suggestion']}")

            # 缺失条款
            missing = r.get("missing_items", [])
            if missing:
                st.markdown("### ❌ 缺失条款")
                for m in missing:
                    st.error(m)

            # 导出
            st.markdown("---")
            if record_id:
                export_buttons(record_id, "contract", "导出审查报告")

            # 追问
            show_followup_chat(
                "contract", result_meta.get("filename", ""),
                result_meta.get("raw_text", ""), r,
            )


# ======================== 文档对比 ========================

elif mode == "🔀 文档对比":
    st.subheader("🔀 文档智能对比")
    st.markdown("上传两份文档，AI 自动对比差异、标注变更、评估风险")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### 📄 文档 A（原始版本）")
        file_a = st.file_uploader("选择文档 A", type=["pdf", "docx", "txt"], key="compare_a")
    with col2:
        st.markdown("#### 📄 文档 B（修改版本）")
        file_b = st.file_uploader("选择文档 B", type=["pdf", "docx", "txt"], key="compare_b")

    if file_a and file_b and st.button("🔀 开始对比", type="primary", key="start_compare"):
        with st.status("🤖 文档对比 Agent 正在逐段对比...", expanded=True) as status:
            result_meta = {}
            try:
                st.write_stream(
                    api_post_stream(
                        "/api/compare-docs-stream",
                        files={
                            "file_a": (file_a.name, file_a.getvalue(), file_a.type),
                            "file_b": (file_b.name, file_b.getvalue(), file_b.type),
                        },
                        result_meta=result_meta,
                    )
                )
            except Exception as e:
                st.error(f"对比失败: {e}")
                st.stop()
            status.update(label="✅ 对比完成", state="complete", expanded=False)

        r = result_meta.get("result")
        if r:
            st.markdown("---")
            st.subheader("📋 对比报告")

            # 概览
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("变更数量", r.get("change_count", 0))
            with col2:
                risk = r.get("risk_level", "未知")
                colors = {"高": "🔴", "中": "🟡", "低": "🟢"}
                st.metric("风险等级", f"{colors.get(risk, '⚪')} {risk}")
            with col3:
                st.metric("对比文件", f"vs")

            st.info(r.get("summary", ""))

            # 逐条变更
            changes = r.get("changes", [])
            if changes:
                st.markdown("### 📝 变更详情")
                for i, c in enumerate(changes, 1):
                    change_type = c.get("type", "")
                    type_emoji = {"新增": "🟢", "删除": "🔴", "修改": "🟡"}.get(change_type, "⚪")
                    with st.expander(f"{type_emoji} 变更{i}: [{change_type}] {c.get('section', '')}", expanded=True):
                        if c.get("old_text"):
                            st.markdown(f"**原文**:")
                            st.error(c["old_text"])
                        if c.get("new_text"):
                            st.markdown(f"**新文**:")
                            st.success(c["new_text"])
                        if c.get("impact"):
                            st.markdown(f"**影响**: {c['impact']}")
                        risk = c.get("risk", "")
                        if risk:
                            st.markdown(f"**风险**: {colors.get(risk, '⚪')} {risk}")

            # 建议
            recommendations = r.get("recommendations", [])
            if recommendations:
                st.markdown("### 💡 建议")
                for rec in recommendations:
                    st.success(rec)


# ======================== 批量处理 ========================

elif mode == "📦 批量处理":
    st.subheader("📦 批量文件处理")
    st.markdown("同时上传多个文档，AI 批量分析，一键生成汇总报告")

    uploaded_files = st.file_uploader(
        "选择多个文件（支持 PDF、Word、TXT）",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        key="batch_upload",
    )

    if uploaded_files:
        st.info(f"已选择 **{len(uploaded_files)}** 个文件：{', '.join(f.name for f in uploaded_files)}")

    if uploaded_files and st.button("🚀 开始批量分析", type="primary", key="batch_analyze"):
        progress_bar = st.progress(0, text="准备中...")
        files_data = [(f.name, f.getvalue(), f.type) for f in uploaded_files]

        with st.spinner(f"正在批量分析 {len(files_data)} 个文件..."):
            resp = requests.post(
                f"{API_BASE}/api/batch-analyze",
                files=[("files", fd) for fd in files_data],
                timeout=600,
            )

        if resp.status_code == 200:
            data = resp.json()
            results = data.get("results", [])

            st.markdown("---")
            st.subheader("📊 批量分析结果")

            # 汇总
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("总文件数", data.get("total", 0))
            with col2:
                st.metric("成功", data.get("success", 0))
            with col3:
                st.metric("失败", data.get("failed", 0))

            # 逐个展示
            for i, r in enumerate(results):
                progress_bar.progress((i + 1) / len(results), text=f"处理完成: {r['filename']}")

                if "error" in r:
                    with st.expander(f"❌ {r['filename']} — 失败", expanded=False):
                        st.error(r["error"])
                else:
                    result = r.get("result", {})
                    with st.expander(f"✅ {r['filename']} — {result.get('doc_type', '未知')}", expanded=False):
                        st.markdown(f"**摘要**: {result.get('summary', '无')}")
                        key_points = result.get("key_points", [])
                        if key_points:
                            st.markdown("**关键信息**:")
                            for kp in key_points[:5]:
                                st.markdown(f"- {kp}")
                        rid = r.get("record_id")
                        if rid:
                            export_buttons(rid, "doc", r["filename"])

            progress_bar.progress(1.0, text="全部完成！")
        else:
            st.error(f"批量分析失败: {resp.text[:200]}")


# ======================== 模块 5: 历史记录 ========================

elif mode == "📜 历史记录":
    st.subheader("📜 历史记录")

    # 搜索和筛选
    col_search, col_filter = st.columns([3, 1])
    with col_search:
        keyword = st.text_input("🔍 搜索", placeholder="输入关键词搜索文件名、摘要、内容...", key="history_search")
    with col_filter:
        type_filter = st.selectbox("📋 类型", ["全部", "分析记录", "写作记录"], key="history_type_filter")

    # 获取数据
    params = {"limit": 100}
    if keyword:
        params["keyword"] = keyword
    data = api_get("/api/records", params=params)

    if data:
        analysis = data.get("analysis", [])
        writing = data.get("writing", [])

        # 根据类型筛选
        show_analysis = type_filter in ("全部", "分析记录")
        show_writing = type_filter in ("全部", "写作记录")

        if not analysis and not writing:
            st.info("📭 暂无记录" + ("（未匹配搜索条件）" if keyword else "，请先使用其他功能"))
        else:
            # 分析记录
            if show_analysis and analysis:
                st.markdown(f"### 📊 分析记录 ({len(analysis)})")
                type_icons = {"doc": "📄", "excel": "📊", "contract": "🔍"}
                for r in analysis:
                    icon = type_icons.get(r["type"], "📋")
                    created = r.get("created_at", "")
                    if created:
                        try:
                            created = datetime.fromisoformat(created).strftime("%Y-%m-%d %H:%M")
                        except Exception:
                            pass
                    col_main, col_del = st.columns([6, 1])
                    with col_main:
                        with st.expander(f"{icon} {created} | {r['filename']} | {r['summary'][:30]}...", expanded=False):
                            st.caption(r.get("summary", ""))
                            # 查看详情
                            if st.button("📋 查看详情", key=f"detail_analysis_{r['id']}"):
                                detail = api_get(f"/api/records/{r['id']}", {"record_type": "analysis"})
                                if detail:
                                    st.json(detail.get("result", {}))
                            export_buttons(r["id"], r["type"], "导出报告")
                    with col_del:
                        st.markdown("<div style='padding-top: 8px'></div>", unsafe_allow_html=True)
                        if st.button("🗑️", key=f"del_analysis_{r['id']}", help="删除此记录"):
                            try:
                                del_resp = requests.delete(
                                    f"{API_BASE}/api/records/{r['id']}",
                                    params={"record_type": "analysis"},
                                    timeout=10,
                                )
                                if del_resp.status_code == 200:
                                    st.success("已删除")
                                    st.rerun()
                                else:
                                    st.error("删除失败")
                            except Exception as e:
                                st.error(f"删除失败: {e}")

            # 写作记录
            if show_writing and writing:
                st.markdown(f"### ✍️ 写作记录 ({len(writing)})")
                for r in writing:
                    created = r.get("created_at", "")
                    if created:
                        try:
                            created = datetime.fromisoformat(created).strftime("%Y-%m-%d %H:%M")
                        except Exception:
                            pass
                    col_main, col_del = st.columns([6, 1])
                    with col_main:
                        with st.expander(f"✍️ {created} | {r['template']} | {r['preview'][:30]}...", expanded=False):
                            st.caption(r.get("preview", ""))
                            # 查看详情
                            if st.button("📋 查看详情", key=f"detail_writing_{r['id']}"):
                                detail = api_get(f"/api/records/{r['id']}", {"record_type": "writing"})
                                if detail:
                                    st.markdown("**写作要求**:")
                                    st.info(detail.get("user_input", ""))
                                    st.markdown("**生成内容**:")
                                    st.markdown(detail.get("content", ""))
                            export_buttons(r["id"], "writing", r["template"])
                    with col_del:
                        st.markdown("<div style='padding-top: 8px'></div>", unsafe_allow_html=True)
                        if st.button("🗑️", key=f"del_writing_{r['id']}", help="删除此记录"):
                            try:
                                del_resp = requests.delete(
                                    f"{API_BASE}/api/records/{r['id']}",
                                    params={"record_type": "writing"},
                                    timeout=10,
                                )
                                if del_resp.status_code == 200:
                                    st.success("已删除")
                                    st.rerun()
                                else:
                                    st.error("删除失败")
                            except Exception as e:
                                st.error(f"删除失败: {e}")


# ======================== 模块 6: 模板管理 ========================

elif mode == "⚙️ 模板管理":
    st.subheader("⚙️ 自定义写作模板")
    st.markdown("创建和管理你自己的写作模板，在「智能写作」中直接使用")

    # 现有模板列表
    tpl_data = api_get("/api/templates")
    all_templates = tpl_data.get("templates", []) if tpl_data else []
    custom_templates = [t for t in all_templates if not t.get("built_in")]

    if custom_templates:
        st.markdown(f"### 📋 自定义模板 ({len(custom_templates)})")
        for t in custom_templates:
            col_main, col_del = st.columns([5, 1])
            with col_main:
                with st.expander(f"📝 {t['name']} — {t.get('description', '')[:40]}", expanded=False):
                    if t.get("fields"):
                        st.markdown("**字段**: " + "、".join(t["fields"]))
                    if t.get("system_prompt_extra"):
                        st.markdown("**额外指令**:")
                        st.code(t["system_prompt_extra"])
            with col_del:
                st.markdown("<div style='padding-top: 8px'></div>", unsafe_allow_html=True)
                if st.button("🗑️", key=f"del_tpl_{t['id']}", help="删除此模板"):
                    try:
                        resp = requests.delete(f"{API_BASE}/api/templates/{t['id']}", timeout=10)
                        if resp.status_code == 200:
                            st.success("已删除")
                            st.rerun()
                        else:
                            st.error("删除失败")
                    except Exception as e:
                        st.error(f"删除失败: {e}")
    else:
        st.info("📭 暂无自定义模板")

    st.markdown("---")
    st.markdown("### ➕ 创建新模板")

    with st.form("new_template"):
        new_name = st.text_input("模板名称", placeholder="例：产品发布稿")
        new_desc = st.text_input("模板描述", placeholder="例：新产品发布新闻稿")
        new_fields = st.text_input("所需字段（逗号分隔）", placeholder="例：产品名称,发布日期,核心卖点")
        new_prompt = st.text_area("额外写作指令（可选）", height=100,
                                   placeholder="例：语气要活泼，面向年轻用户群体，适当使用 emoji")
        submitted = st.form_submit_button("✅ 创建模板", type="primary")
        if submitted:
            if not new_name.strip():
                st.error("模板名称不能为空")
            else:
                fields_list = [f.strip() for f in new_fields.split(",") if f.strip()] if new_fields else []
                resp = requests.post(f"{API_BASE}/api/templates", json={
                    "name": new_name.strip(),
                    "description": new_desc.strip(),
                    "fields": fields_list,
                    "system_prompt_extra": new_prompt.strip(),
                }, timeout=10)
                if resp.status_code == 200:
                    st.success(f"模板「{new_name}」创建成功！")
                    st.rerun()
                else:
                    detail = resp.json().get("detail", resp.text)
                    st.error(f"创建失败: {detail}")


# ======================== 页脚 ========================

st.markdown("---")
st.markdown(
    '<p style="text-align:center; color:#bbb; font-size:0.8rem;">'
    'OfficeAI v3.0 · 多智能体协作 · 流式输出 · 数据可视化 · 2026 豫章师范学院 AI 应用竞赛参赛作品</p>',
    unsafe_allow_html=True,
)
