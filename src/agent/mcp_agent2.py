import asyncio
from pathlib import Path
from dotenv import load_dotenv
# 显式指定 .env 路径：load_dotenv() 默认是从“当前工作目录”往上找，
# 脚本在 src/agent 下而 cwd 在别处时会找不到，于是 os.environ[...] 直接 KeyError
load_dotenv(Path(__file__).resolve().parents[2] / ".env")
from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient

from agent.my_llm import llm

token = "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJkZXZfdXNlciIsImlzcyI6Imh0dHBzOi8vd3d3LmZ6Yy5jb20iLCJpYXQiOjE3OTYwMjA1MDIsImV4cCI6MTc5NjAyNDEwMiwiYXVkIjoibWctZGV2LXNlcnZlciIsInNjb3BlIjoiZnpjIGludm9rZV90b29scyJ9.I6IgJ1gT1Z17ZExU_iRbB0rzGW4dPfp8wOYGmDw_iu_O1178ySex81oPKSqi9D4POzJ95OC9vbQUGfinOo493C6N0b9SdYWe3GJok5WkPv0sN1Enpif83Z9TvVwNKL_Gp97YBbGe6b6VL8PmJxmQ3WVQG4yReDk-P3Qw1xDa47T3-YcjjbxJW2qbemM17ilBkHnlnqF1qEFsVTD381QMYaBRT0XZgY_gL4EfuDZLt8oKv20QMuDED_mL0hODXwK3xWqD1hvLT10fo0eju5yQYgdEeyM-gi1xlFUklb56EYtYZSvqlLWEYa6cGPGPYTjFHFftkp4j6LdT7vaRh2EtbA"
#Python MCP服务端连接配置
python_mcp_server_config = {
    'url': 'http://127.0.0.1:7070/streamable',
    'transport': 'streamable_http',
    'headers' : {  #在客户端加入的请求头，传入拿到的token
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json',
    }
}


#MCP客户端
mcp_client = MultiServerMCPClient({
    'python_mcp': python_mcp_server_config,
    # 'zhipu_mcp': zhipu_web_search,
})

#使用异步函数创建agent智能体（必须是异步环境）
async def create_my_agent():
    mcp_tools = await mcp_client.get_tools()
    print(mcp_tools)
    # prompt / resources 是"有就取、没有就跳过"，避免缺资源时整个 graph 加载失败
    try:
        p = await mcp_client.get_prompt(server_name='python_mcp',prompt_name='ask_about_topic',arguments={'topic':'深度学习'})
        print(p)
    except Exception as e:
        print(f"[skip] 获取 prompt 失败: {type(e).__name__}: {e}")
    try:
        datas = await mcp_client.get_resources(server_name='python_mcp',uris='resources://config')
        print(datas)
    except Exception as e:
        print(f"[skip] 获取 resources 失败: {type(e).__name__}: {e}")


    return create_agent(
        llm,                      # 原来第一个位置参数 llm
        tools=mcp_tools,
        system_prompt="你是一个智能助手，尽量调用工具回答用户的问题",
    )

agent = asyncio.run(create_my_agent()) #异步函数不能在非异步的环境中执行，这样写就可以把智能体对外暴露出来了