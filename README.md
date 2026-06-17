# office-agent
**<div align="center">

# 🏢 OfficeAI — 智能办公助手

**基于大语言模型的多智能体协作办公系统**

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.31+-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

文档分析 · 表格洞察 · 智能写作 · 合同审查 · 文档对比 · 批量处理

</div>

---

## 📖 项目简介

OfficeAI 是一款面向日常办公场景的 AI 助手系统，通过 6 个专业化 AI Agent 协同工作，覆盖文档分析、数据洞察、内容生成、合同审查、文档对比等核心办公需求。系统采用全链路流式输出方案，所有分析过程实时可见；分析结果结构化呈现并自动生成可视化图表，支持 Word/PDF 双格式一键导出。

## ✨ 核心功能

<table>
<tr>
<td width="50%">

### 📄 文档智能分析
上传 PDF/Word/TXT，AI 自动提取：
- 内容摘要与核心观点
- 关键信息与实体识别
- 待办事项与截止时间
- 紧急程度判断

</td>
<td width="50%">

### 📊 表格数据洞察
上传 Excel/CSV，AI 自动分析：
- 关键统计指标计算
- 趋势识别与异常检测
- 自动生成可视化图表
- 可执行的行动建议

</td>
</tr>
<tr>
<td>

### ✍️ 智能写作
- 6 种内置模板（公文/邮件/报告/纪要/策划/申请）
- 支持自定义写作模板
- 流式实时生成
- 一键导出 Word/PDF

</td>
<td>

### 🔍 合同智能审查
- 12 个维度逐条审查
- 🔴高/🟡中/🟢低 风险标注
- 缺失条款提醒
- 风险评分（0-100）

</td>
</tr>
<tr>
<td>

### 🔀 文档智能对比
- 逐段对比两份文档
- 🟢新增/🔴删除/🟡修改 标注
- 变更影响评估
- 适合合同版本审阅

</td>
<td>

### 📦 批量处理 & 💬 追问对话
- 多文件批量分析，汇总报告
- 分析后多轮追问，深度交互
- 自动携带上下文
- 流式实时回答

</td>
</tr>
</table>

### 更多功能

| 功能 | 说明 |
|:---|:---|
| 🏠 仪表盘 | 数据概览、7 天趋势图、最近操作、快捷入口 |
| 👁️ 文件预览 | 上传后先预览解析内容，确认再分析 |
| ⚙️ 自定义模板 | 创建个性化写作模板，存入数据库 |
| 📥 双格式导出 | 所有结果支持 Word + PDF 一键导出 |
| 📜 历史记录 | 关键词搜索、类型筛选、删除、详情查看 |

## 🏗️ 技术架构

```
┌───────────────────────────────────────────────────┐
│                  前端 (Streamlit)                   │
│    仪表盘 │ 文档分析 │ 表格分析 │ 写作 │ 合同 ...   │
└────────────────────────┬──────────────────────────┘
                         │  HTTP / SSE
┌────────────────────────▼──────────────────────────┐
│                  后端 (FastAPI)                     │
│  ┌────────────────────────────────────────────┐   │
│  │            Agent 协作层 (6 个 Agent)         │   │
│  │  DocAnalyzer │ ExcelAnalyzer │ Writer       │   │
│  │  ContractReviewer │ DocCompare │ FollowUp   │   │
│  └───────────────────┬────────────────────────┘   │
│                      │                            │
│  ┌───────────────────▼────────────────────────┐   │
│  │       LLM 服务层 (OpenAI 兼容接口)           │   │
│  │  chat() │ chat_stream() │ chat_json()       │   │
│  └────────────────────────────────────────────┘   │
│  ┌────────────────────────────────────────────┐   │
│  │   文件解析层 (PDF / Word / Excel / CSV)      │   │
│  └────────────────────────────────────────────┘   │
│  ┌────────────────────────────────────────────┐   │
│  │       数据持久层 (SQLAlchemy + SQLite)        │   │
│  └────────────────────────────────────────────┘   │
└───────────────────────────────────────────────────┘
```

### 技术栈

| 层面 | 技术 |
|:---|:---|
| 前端 | Streamlit 1.58+ |
| 后端 | FastAPI + Uvicorn |
| 数据库 | SQLite + SQLAlchemy 2.0 |
| LLM | OpenAI 兼容 API（DeepSeek / mimo） |
| 流式通信 | SSE (Server-Sent Events) |
| 文件解析 | python-docx, pdfplumber, openpyxl, pandas |
| 数据可视化 | Streamlit Charts + Matplotlib |
| 文档导出 | python-docx (Word) + reportlab (PDF) |
| 测试 | pytest（25 个单元测试） |

## 🚀 快速开始

### 环境要求

- Python 3.10+
- LLM API Key（推荐 [DeepSeek](https://platform.deepseek.com)）

### 安装与运行

```bash
# 1. 克隆项目
git clone https://github.com/你的用户名/OfficeAI.git
cd OfficeAI/office-agent

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 API Key
cp .env.example .env
# 编辑 .env，填入你的 LLM_API_KEY

# 4. 一键启动
python run.py
```

启动后自动打开浏览器：

| 服务 | 地址 |
|:---|:---|
| 前端界面 | http://localhost:8501 |
| 后端 API 文档 | http://localhost:8000/docs |

### 运行测试

```bash
python -m pytest tests/ -v
```

## 📁 项目结构

```
OfficeAI/
├── README.md                           # 项目说明
├── .gitignore
└── office-agent/
    ├── main.py                         # FastAPI 后端 (1000+ 行)
    ├── app.py                          # Streamlit 前端 (1200+ 行)
    ├── config.py                       # 项目配置
    ├── models.py                       # 数据库模型 (4 张表)
    ├── db.py                           # 数据库初始化
    ├── llm_service.py                  # LLM API 封装 (含流式)
    ├── file_parser.py                  # 多格式文件解析器
    ├── run.py                          # 一键启动脚本
    ├── .env.example                    # 环境变量模板
    ├── requirements.txt                # 依赖清单
    ├── 说明书.md                        # 项目说明书
    ├── 答辩技术QA.md                    # 答辩准备文档
    ├── agents/                         # AI Agent 模块
    │   ├── base.py                     # Agent 基类 (模板方法模式)
    │   ├── doc_analyzer.py             # 文档分析 Agent
    │   ├── excel_analyzer.py           # 表格分析 Agent
    │   ├── writing_assistant.py        # 智能写作 Agent
    │   ├── contract_reviewer.py        # 合同审查 Agent
    │   ├── doc_compare.py              # 文档对比 Agent
    │   └── follow_up.py                # 追问对话 Agent
    ├── tests/                          # 单元测试
    │   ├── test_file_parser.py         # 文件解析测试 (14 个)
    │   └── test_llm_service.py         # LLM 服务测试 (11 个)
    ├── data/                           # SQLite 数据库
    ├── exports/                        # 导出文件目录
    └── test_files/                     # 测试用例文件
```

## 🔧 设计亮点

### 1. 全链路流式输出

```
LLM API (stream) → 后端 (SSE) → 前端 (st.write_stream)
```

从大模型到用户屏幕全链路流式，分析过程实时可见，用户无需等待。

### 2. 多 Agent 协作架构

采用**模板方法模式**，所有 Agent 继承 `BaseAgent` 基类：

```python
class BaseAgent(ABC):
    def build_system_prompt(**kwargs) -> str  # 子类实现
    def build_user_prompt(**kwargs) -> str    # 子类实现
    async def run_json_stream(**kwargs)       # 流式调用 + JSON 解析
```

每个 Agent 针对特定场景优化 Prompt，实现结构化输出。

### 3. 结构化分析 + 自动可视化

AI 返回 JSON 结构化数据，前端自动渲染：
- **指标卡片** (`st.metric`)
- **趋势图表** (`st.line_chart` / `st.bar_chart`)
- **饼图分布** (`matplotlib`)
- **数据表格** (`st.dataframe`)

## 📄 License

[MIT](LICENSE)

---

<div align="center">

**🏢 OfficeAI v3.0** · 多智能体协作 · 流式输出 · 数据可视化

</div>
**
