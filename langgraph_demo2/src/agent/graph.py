from typing import TypedDict, Literal

from langchain_core.output_parsers import StrOutputParser
from langgraph.constants import START, END
from langgraph.graph import StateGraph
from pydantic import BaseModel,Field

from agent.my_llm import llm


#定义状态
class State(TypedDict):
    joke: str   # 生成的冷笑话内容
    topic : str  #用户指定的主题
    feedback : str  # 改进建议
    funny_or_not : str # 幽默评级
    revision_count : int # 已评审次数，用于强制收敛，防止无限回环

# 结构化输出模型（用于LLM评估反馈）
class FeedBack(BaseModel):
    """使用此工具来结构化你的响应"""
    grade: Literal["funny","not funny"] = Field(
        description="判断笑话是否幽默",
        examples=["funny","not funny"]
    )
    feedback: str = Field(
        description="若不幽默，提供改进意见",
        examples=["可以加入双关语或意外结局"],
    )


#定义节点函数
def generator_func(state: State,config):
    """由大模型生成一个冷笑话的节点"""
    prompt = (
        f"根据反馈改进笑话:{state['feedback']}\n主题:{state['topic']}"
        if state.get("feedback",None)
        else f"创作一个关于{state['topic']}的笑话"
    )
    # 更新state中joke，方法一
    # resp = llm.invoke(prompt) #返回值是ai_message对象
    # return {'joke':resp.content}
    #方法二，输出解析器对象
    chain = llm | StrOutputParser()
    resp = chain.invoke(prompt)
    return {'joke':resp}

def evaluator_func(state: State,config):
    """评估状态中的冷笑话"""
    chain = llm.with_structured_output(FeedBack) #指定输出模板
    # llm.bind_tools([FeedBack])
    resp = chain.invoke(
        f"评估此笑话的幽默程度：\n{state['joke']}\n"
        "注意：幽默应包含意外性或巧妙措辞"
    )
    return {
        'feedback':resp.feedback,
        'funny_or_not':resp.grade,
        'revision_count': state.get('revision_count', 0) + 1  #每评审一次就+1
    }

#条件边的路由函数
def route_func(state: State) -> str :
    """动态路由决策函数"""
    #最多改稿3次：即使仍评为 not funny 也强制通过，避免死循环烧 token
    if state.get('revision_count', 0) >= 3:
        return 'Accepted'
    return (
        'Accepted'
        if state.get("funny_or_not",None) == "funny"
        else "Rejected + Feedback"
    )

#构建一个工作流
builder = StateGraph(State)

#添加一些节点
builder.add_node('generator',generator_func)
builder.add_node('evaluator',evaluator_func)

builder.add_edge(START,'generator')
builder.add_edge('generator','evaluator')
builder.add_conditional_edges(
    'evaluator',
    route_func,
    {
        'Accepted':END,
        "Rejected + Feedback":'generator'
    }
)

graph = builder.compile()