"""一键启动 OfficeAI"""

import subprocess
import sys
import time
import webbrowser
import os
from pathlib import Path

# Windows 终端中文支持
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from config import API_PORT, FRONTEND_PORT, LLM_API_KEY


def check_env():
    if not LLM_API_KEY or LLM_API_KEY.startswith("sk-xxx"):
        print("=" * 55)
        print("⚠️  未配置 LLM API Key！")
        print("  1. 复制 .env.example → .env")
        print("  2. 填入 LLM_API_KEY=sk-xxx")
        print("  推荐: https://platform.deepseek.com (免费)")
        print("=" * 55)
        resp = input("继续启动？(y/N): ").strip().lower()
        if resp != "y":
            sys.exit(0)


def main():
    os.chdir(Path(__file__).parent)
    print("=" * 50)
    print("  🏢 OfficeAI — 智能办公助手")
    print("  文档分析 · 表格洞察 · 智能写作 · 合同审查")
    print("=" * 50)
    check_env()

    print(f"🚀 启动后端 (端口 {API_PORT})...")
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", str(API_PORT)],
    )
    time.sleep(2)

    print(f"🎨 启动前端 (端口 {FRONTEND_PORT})...")
    frontend = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py",
         "--server.port", str(FRONTEND_PORT), "--server.headless", "true",
         "--browser.gatherUsageStats", "false"],
    )
    time.sleep(3)

    url = f"http://localhost:{FRONTEND_PORT}"
    print(f"\n✅ 已启动! 前端: {url}  后端: http://localhost:{API_PORT}/docs\n")
    try:
        webbrowser.open(url)
    except Exception:
        pass

    try:
        frontend.wait()
    except KeyboardInterrupt:
        print("\n🛑 关闭中...")
        backend.terminate()
        frontend.terminate()
        print("👋 已关闭")


if __name__ == "__main__":
    main()
