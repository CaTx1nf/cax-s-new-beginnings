"""文件解析器 — 支持 PDF / Word / Excel / TXT"""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

MAX_TEXT_LEN = 50000  # 最大送入 LLM 的字符数


def parse_uploaded_file(file_bytes: bytes, filename: str) -> str:
    """统一入口：根据扩展名分发解析，返回纯文本。"""
    ext = Path(filename).suffix.lower()
    try:
        if ext == ".txt":
            return _parse_txt(file_bytes)
        elif ext == ".pdf":
            return _parse_pdf(file_bytes)
        elif ext in (".docx", ".doc"):
            return _parse_docx(file_bytes)
        elif ext in (".xlsx", ".xls"):
            return _parse_excel(file_bytes)
        elif ext == ".csv":
            return _parse_csv(file_bytes)
        else:
            raise ValueError(f"不支持的文件格式: {ext}")
    except ValueError:
        raise
    except Exception as e:
        logger.exception("文件解析失败: %s", filename)
        raise ValueError(f"文件解析失败 ({filename}): {str(e)}") from e


def _parse_txt(data: bytes) -> str:
    for enc in ("utf-8", "gbk", "gb2312", "latin-1"):
        try:
            return data.decode(enc)[:MAX_TEXT_LEN]
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("utf-8", errors="ignore")[:MAX_TEXT_LEN]


def _parse_pdf(data: bytes) -> str:
    import pdfplumber
    import io

    text_parts = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages[:100]:  # 最多 100 页
            t = page.extract_text()
            if t:
                text_parts.append(t)
    result = "\n".join(text_parts)
    if not result.strip():
        # fallback: PyPDF2
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(io.BytesIO(data))
            for p in reader.pages[:100]:
                t = p.extract_text()
                if t:
                    text_parts.append(t)
            result = "\n".join(text_parts)
        except Exception:
            pass
    return result[:MAX_TEXT_LEN] if result else "（无法提取文本内容）"


def _parse_docx(data: bytes) -> str:
    from docx import Document
    import io

    doc = Document(io.BytesIO(data))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

    # 也提取表格内容
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            paragraphs.append(" | ".join(cells))

    return "\n".join(paragraphs)[:MAX_TEXT_LEN]


def _parse_excel(data: bytes) -> str:
    import pandas as pd
    import io

    xls = pd.ExcelFile(io.BytesIO(data))
    parts = []
    for sheet_name in xls.sheet_names[:10]:  # 最多 10 个 sheet
        df = pd.read_excel(xls, sheet_name=sheet_name)
        parts.append(f"=== Sheet: {sheet_name} ===")
        parts.append(f"行数: {len(df)}, 列数: {len(df.columns)}")
        parts.append(f"列名: {', '.join(str(c) for c in df.columns)}")
        # 基本统计
        desc = df.describe(include="all")
        parts.append(desc.to_string())
        parts.append("")
        # 前 20 行样本
        parts.append("前 20 行数据:")
        parts.append(df.head(20).to_string(index=False))
        parts.append("")
    return "\n".join(parts)[:MAX_TEXT_LEN]


def _parse_csv(data: bytes) -> str:
    import pandas as pd
    import io

    for enc in ("utf-8", "gbk", "gb2312", "latin-1"):
        try:
            df = pd.read_csv(io.BytesIO(data), encoding=enc)
            break
        except Exception:
            continue
    else:
        df = pd.read_csv(io.BytesIO(data), encoding="utf-8", errors="ignore")

    parts = [
        f"行数: {len(df)}, 列数: {len(df.columns)}",
        f"列名: {', '.join(str(c) for c in df.columns)}",
        df.describe(include="all").to_string(),
        "",
        "前 20 行数据:",
        df.head(20).to_string(index=False),
    ]
    return "\n".join(parts)[:MAX_TEXT_LEN]


def parse_to_dataframe(file_bytes: bytes, filename: str):
    """解析 Excel/CSV 文件，返回可图表化的数据摘要。

    返回 dict：
      columns — 列名列表
      numeric_columns — 数值列名列表
      categorical_columns — 分类列名列表
      row_count — 总行数
      sample_data — 前 50 行 dict 列表（可直接转 DataFrame）
      numeric_stats — 数值列的 describe() dict
      chart_data — {列名: [values]} 供前端直接绑图
    """
    import pandas as pd
    import io

    ext = Path(filename).suffix.lower()
    try:
        if ext in (".xlsx", ".xls"):
            df = pd.read_excel(io.BytesIO(file_bytes))
        elif ext == ".csv":
            for enc in ("utf-8", "gbk", "gb2312", "latin-1"):
                try:
                    df = pd.read_csv(io.BytesIO(file_bytes), encoding=enc)
                    break
                except Exception:
                    continue
            else:
                df = pd.read_csv(io.BytesIO(file_bytes), encoding="utf-8", errors="ignore")
        else:
            return None
    except Exception as e:
        logger.warning("DataFrame 解析失败: %s", e)
        return None

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

    # 构建 chart_data：数值列的前 100 个值
    chart_data = {}
    for col in numeric_cols[:6]:  # 最多 6 个数值列
        chart_data[col] = df[col].dropna().head(100).tolist()

    # 如果有分类列，取第一列作为可能的 x 轴标签
    labels = None
    if categorical_cols:
        first_cat = categorical_cols[0]
        labels = df[first_cat].head(100).tolist()

    # 数值列统计
    numeric_stats = {}
    if numeric_cols:
        desc = df[numeric_cols].describe()
        for col in numeric_cols:
            numeric_stats[col] = {
                stat: round(float(desc.loc[stat, col]), 2)
                if not pd.isna(desc.loc[stat, col]) else None
                for stat in desc.index
            }

    # 前 50 行样本
    sample_df = df.head(50)
    sample_data = sample_df.to_dict(orient="records")

    return {
        "columns": df.columns.tolist(),
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "row_count": len(df),
        "sample_data": sample_data,
        "numeric_stats": numeric_stats,
        "chart_data": chart_data,
        "labels": labels,
    }
