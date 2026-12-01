# 放在 src/agent/my_llm.py（和 graph.py 同目录）
# 环境变量统一从 env_utils 拿：import 它时 load_dotenv 已执行，这里不用再加载 .env
import os

from agent.env_utils import DASHSCOPE_API_KEY, LLM_MODEL

from langchain_openai import ChatOpenAI
from pydantic import SecretStr

llm = ChatOpenAI(
    model=LLM_MODEL or "deepseek-flash",
    temperature=0.8,
    api_key=SecretStr(DASHSCOPE_API_KEY),
    base_url=os.getenv("LLM_BASE_URL", "https://api.deepseek.com"),
)

if __name__ == "__main__":
    print(llm.invoke("你好").content)