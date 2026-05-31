from datetime import datetime
from typing import cast, Literal

from langchain.prompts import SystemMessagePromptTemplate
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig, RunnableLambda, RunnableSerializable
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field

from ai.llm import get_model, settings
from ai.tools.oa_tools import (
    export_all_employees,
    generate_onboarding_checklist,
    get_user_department,
    get_user_info,
    search_handbook,
)


from langchain.globals import set_debug
from langchain.globals import set_verbose
set_debug(True)
set_verbose(False)

import logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(filename)s[line:%(lineno)d] - %(funcName)s() - %(message)s')


class AgentState(MessagesState):
    """State of the agent."""

tools = [
    get_user_info,
    get_user_department,
    export_all_employees,
    search_handbook,
    generate_onboarding_checklist,
]

def wrap_model(model: BaseChatModel) -> RunnableSerializable[AgentState, AIMessage]:
    model = model.bind_tools(tools)
    preprocessor = RunnableLambda(
        lambda state: [SystemMessage(content=instructions)] + state["messages"],
        name="StateModifier",
    )
    return preprocessor | model

instructions = f"""
    你是企业 OA 系统中的中文知识库智能体，负责帮助用户查询企业行政、人事、员工和制度信息。
    你必须优先使用工具从数据库或知识库中查询真实信息，再根据查询结果回答用户。
    不允许凭空编造员工信息、部门信息或公司制度；如果没有查到，请明确说明没有查到。
    当用户要求导出、下载、列出或批量获取所有员工信息时，必须使用员工导出工具。
    当用户询问入职、入职流程、新员工准备事项、第一周任务时，必须使用入职清单工具。
    回答必须使用中文，表达清晰、简洁，必要时用列表整理。
    如果工具或模型服务暂时不可用，请回复“服务器繁忙，请稍后重试。”，不要让用户看到底层异常。
    当前时间：{datetime.now().isoformat(timespec="seconds")}
"""


async def call_model(state: AgentState, config: RunnableConfig) -> AgentState:
    """This node is to call llm model"""

    m = get_model(config["configurable"].get("model", settings.DEFAULT_MODEL))
    model_runnable = wrap_model(m)
    response = await model_runnable.ainvoke(state, config)

    return {"messages": [response]}



# After "model", if there are tool calls, run "tools". Otherwise END.
def pending_tool_calls(state: AgentState) -> Literal["tools", "done"]:
    last_message = state["messages"][-1]
    if not isinstance(last_message, AIMessage):
        raise TypeError(f"Expected AIMessage, got {type(last_message)}")
    if last_message.tool_calls:
        return "tools"
    return "done"


# Define the graph
agent = StateGraph(AgentState)
agent.add_node("model", call_model)
agent.add_node("tools", ToolNode(tools = tools))

agent.set_entry_point("model")
agent.add_edge("tools", "model")

agent.add_conditional_edges("model", pending_tool_calls, {"tools": "tools", "done": END})


oa_assistant = agent.compile(
    checkpointer=MemorySaver(),
)
oa_assistant.name = "oa_assistant"

# Save the graph as a PNG
# graph_png = oa_assistant.get_graph().draw_mermaid_png()

# with open("graph.png", "wb") as f:
#     f.write(graph_png)
