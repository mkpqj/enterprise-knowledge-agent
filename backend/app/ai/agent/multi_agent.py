from langgraph_supervisor import create_supervisor
from langgraph.prebuilt import create_react_agent
from ai.llm import get_model, settings
from langgraph.checkpoint.memory import InMemorySaver
from langgraph_supervisor.handoff import create_forward_message_tool


from dotenv import load_dotenv
load_dotenv()

from langchain.globals import set_debug
from langchain.globals import set_verbose

set_debug(True)
set_verbose(False)

model = get_model(settings.DEFAULT_MODEL)
#  Agent
math_agent = create_react_agent(
    model=model,
    prompt="你是数学专家，负责用中文逐步解答数学、计算、代数等问题，不回答编程相关问题。",
    tools=[],
    name="math_agent"
).with_config(tags=["skip_stream"])

# Programming expert agent
code_agent = create_react_agent(
    model=model,
    prompt="你是编程专家，负责用中文解决代码、算法和工程问题，不回答数学专项问题。",
    tools=[],
    name="code_agent"
).with_config(tags=["skip_stream"])

# General agent
general_agent = create_react_agent(
    model=model,
    prompt="你是通用中文助手，负责回答数学和编程以外的一般问题。",
    tools=[],
    name="general_agent"
).with_config(tags=["skip_stream"])

forwarding_tool = create_forward_message_tool("supervisor") # The argument is the name to assign to the resulting forwarded message

# Create a supervisor
supervisor = create_supervisor(
    agents=[general_agent, code_agent, math_agent],
    model=model,
    # full_history full message record, last_message output of the last agent
    output_mode="last_message",
    prompt=(
       """
       你是一个多智能体调度器，负责管理以下智能体：
        - math_agent：处理数学、计算、代数等问题。
        - code_agent：处理编程、算法、代码相关问题。
        - general_agent：处理其他通用问题。
        
        请根据用户问题选择最合适的智能体处理。
        如果问题与数学或编程相关，请选择 math_agent 或 code_agent；其他通用问题请选择 general_agent。
        如果被调度的智能体已经给出答案，你可以直接返回该答案，不需要再次思考。

        注意：一次只能调用一个工具，不能并行调用多个工具。所有回答都必须使用中文。

        """
    ),
    
    add_handoff_back_messages=False,
    parallel_tool_calls=False,
    tools=[forwarding_tool]

)

checkpointer = InMemorySaver()

supervisor_agent = supervisor.compile(checkpointer=checkpointer)

