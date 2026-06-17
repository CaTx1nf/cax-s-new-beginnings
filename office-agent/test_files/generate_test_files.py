"""一键生成所有模块测试文件 → test_files/ 目录"""

import os
import sys
import io
from pathlib import Path

# Windows 终端 UTF-8 输出兼容
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

OUT = Path(__file__).parent / "test_files"
OUT.mkdir(exist_ok=True)


# ============================================================
# 1. TXT 文件
# ============================================================

NOTICE_TXT = """豫章师范学院文件
校团字〔2026〕12号

关于举办 2026 年"人工智能应用"竞赛的通知

各院系团委、学生会：

为深入贯彻落实国家关于加快发展新一代人工智能的决策部署，激发我校学生
对人工智能技术的学习热情和应用创新能力，经研究决定，举办 2026 年豫章师范
学院"人工智能应用"竞赛。现将有关事项通知如下：

一、竞赛时间
    报名截止：2026 年 6 月 20 日 17:00
    初赛时间：2026 年 6 月 25 日
    决赛时间：2026 年 7 月 5 日

二、竞赛地点
    初赛：各院系机房
    决赛：学术报告厅

三、竞赛赛道
    1. 算法赛道：机器学习、深度学习算法设计与优化
    2. 智能体赛道：AI Agent 开发与应用
    3. 创意赛道：AI 与教育、文化、艺术的融合创新

四、参赛对象
    全体在校学生，可个人或组队（每队不超过 3 人）参赛。

五、奖项设置
    一等奖 2 名，奖金 2000 元/队
    二等奖 5 名，奖金 1000 元/队
    三等奖 10 名，奖金 500 元/队
    优秀奖若干

六、报名方式
    请各院系于 6 月 20 日前将参赛名单汇总表发至校团委邮箱：
    tuanwei@yzsf.edu.cn，联系人：张老师，电话：0791-87545143。

七、其他事项
    1. 各院系要高度重视，积极组织动员学生参赛。
    2. 参赛作品须为原创，不得抄袭。
    3. 决赛要求准备 PPT 汇报，限时 8 分钟。

特此通知。

                                         豫章师范学院团委
                                         2026 年 6 月 10 日
"""

CONTRACT_TXT = """技术服务合同

甲方（委托方）：南昌XX科技有限公司
法定代表人：李明
地址：南昌市高新区创新路 168 号

乙方（受托方）：深圳YY软件有限公司
法定代表人：王强
地址：深圳市南山区科技园南区

经甲乙双方友好协商，就甲方委托乙方开发"智慧校园管理系统"事宜，达成如下协议：

第一条 项目内容
乙方为甲方开发智慧校园管理系统，包含学生管理、教务管理、财务管理、宿舍管理
四大模块，具体功能以甲方需求文档为准。

第二条 开发周期
自合同签订之日起 60 个自然日内完成开发并交付使用。

第三条 合同价款及支付
项目总价款为人民币叁拾万元整（￥300,000.00）。
支付方式：签订合同后支付 50%，项目验收后支付剩余 50%。
乙方收款账户：工商银行深圳南山支行 6222XXXXXXXXXXX1234

第四条 验收标准
以甲方满意为准。

第五条 知识产权
项目完成后，甲方拥有源代码所有权及使用权，但乙方有权在其他项目中复用
通用组件和框架代码。

第六条 违约责任
如乙方未能按期交付，每日按合同总价的千分之一支付违约金，违约金总额不
超过合同总价的 20%。如甲方未按期付款，应支付相应的违约金。

第七条 保密条款
双方应对合作过程中获知的对方商业秘密予以保密，保密期限为合同终止后 1 年。

第八条 争议解决
因本合同引起的争议，双方协商解决；协商不成的，提交南昌仲裁委员会仲裁。

第九条 合同生效
本合同自双方盖章之日起生效。

甲方（盖章）：                        乙方（盖章）：

日期：                               日期：
"""

SALES_CSV = """月份,部门,销售额（万元）,成本（万元）,利润（万元）,客户数,满意度
2025年1月,市场部,45.2,28.5,16.7,120,4.2
2025年1月,研发部,12.3,8.1,4.2,35,4.5
2025年1月,销售部,78.6,42.3,36.3,210,4.0
2025年2月,市场部,38.9,25.1,13.8,105,4.1
2025年2月,研发部,15.7,9.3,6.4,40,4.3
2025年2月,销售部,65.4,38.2,27.2,185,3.9
2025年3月,市场部,52.1,31.8,20.3,138,4.3
2025年3月,研发部,18.9,10.5,8.4,48,4.6
2025年3月,销售部,82.3,45.6,36.7,225,4.1
2025年4月,市场部,48.7,30.2,18.5,125,4.0
2025年4月,研发部,20.1,11.8,8.3,52,4.4
2025年4月,销售部,70.8,40.1,30.7,198,3.8
2025年5月,市场部,55.3,33.6,21.7,142,4.2
2025年5月,研发部,22.4,12.9,9.5,55,4.5
2025年5月,销售部,88.5,48.0,40.5,240,4.2
2025年6月,市场部,60.2,36.0,24.2,155,4.4
2025年6月,研发部,25.6,14.2,11.4,60,4.7
2025年6月,销售部,95.1,50.5,44.6,260,4.3
"""


def write_all():
    (OUT / "学校通知.txt").write_text(NOTICE_TXT, encoding="utf-8")
    (OUT / "技术服务合同.txt").write_text(CONTRACT_TXT, encoding="utf-8")
    (OUT / "销售数据.csv").write_text(SALES_CSV, encoding="utf-8")
    print(f"✅ TXT/CSV 测试文件已生成 → {OUT}")

    # DOCX
    try:
        from docx import Document
        for name, text in [("学校通知", NOTICE_TXT), ("技术服务合同", CONTRACT_TXT)]:
            doc = Document()
            doc.add_paragraph(text)
            doc.save(str(OUT / f"{name}.docx"))
            print(f"✅ {name}.docx")
    except ImportError:
        print("⚠️ python-docx 未安装，跳过 DOCX")

    # XLSX
    try:
        import pandas as pd
        import io
        df = pd.read_csv(io.StringIO(SALES_CSV))
        df.to_excel(str(OUT / "销售数据.xlsx"), index=False)
        print("✅ 销售数据.xlsx")
    except ImportError:
        print("⚠️ pandas/openpyxl 未安装，跳过 XLSX")

    # PDF (用 reportlab 或 fpdf2，都没有则跳过)
    pdf_done = False
    try:
        from fpdf import FPDF
        for name, text in [("学校通知", NOTICE_TXT), ("技术服务合同", CONTRACT_TXT)]:
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=10)
            for line in text.split("\n"):
                safe = line[:100].encode("latin-1", errors="replace").decode("latin-1")
                pdf.cell(200, 6, txt=safe, ln=True)
            pdf.output(str(OUT / f"{name}.pdf"))
            print(f"✅ {name}.pdf")
        pdf_done = True
    except ImportError:
        pass

    if not pdf_done:
        print("⚠️ fpdf2 未安装，跳过 PDF（可选，不影响其他文件使用）")

    print(f"\n📁 所有文件在: {OUT}")
    print("📄 文档分析 → 学校通知.txt / .docx / .pdf")
    print("📊 表格分析 → 销售数据.csv / .xlsx")
    print("🔍 合同审查 → 技术服务合同.txt / .docx / .pdf")
    print("✍️ 智能写作 → 直接在 app 中输入要点即可")


if __name__ == "__main__":
    write_all()
