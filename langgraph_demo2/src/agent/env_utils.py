import os
from pathlib import Path

from dotenv import load_dotenv

# 显式指定 .env 路径，避免 cwd 不在项目根时读不到；override=True 让 .env 覆盖系统同名变量
load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=True)

DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL")
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY")