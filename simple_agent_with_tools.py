from langgraph.graph import StateGraph, START, END
from get_model import model
import os
from langgraph.graph.message import add_messages
from langchain.messages import ToolMessage
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, BaseMessage

from typing import TypedDict, Union, Annotated, Sequence
from langchain.tools import tool

from fastmcp.client.transports import StreamableHttpTransport
from fastmcp import Client
import asyncio

# Math Tools
@tool(description="Add two numbers")
def add(a: float, b: float) -> float:
    """Add two numbers together."""
    return a + b

@tool(description="Subtract second number from first")
def subtract(a: float, b: float) -> float:
    """Subtract b from a."""
    return a - b

tools = [add, subtract]
tools_by_name = {tool.name: tool for tool in tools}


transport = StreamableHttpTransport(url="http://localhost:8000/mcp")

client = Client(transport=transport)
# async with client:
#     tools = await client.list_tools()
#     print("🧰 Available tools:", [t.name for t in tools])


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]


async def executer(state: AgentState) -> AgentState:
    # client = Client(transport=transport)
    async with client:
        tools = await client.list_tools()
        print("🧰 Available tools:", [t.name for t in mcp_tools])


    model_with_tool = model.bind_tools(tools)
    messages = state['messages']
    system_prompt = "You are helpful assistance for math operations, perform math operation using tools"
    response = model_with_tool.invoke([system_prompt] + messages)
    # if response.tool_calls:
    #     return response.tool_calls
    print("executer node")
    # print(state)
    return {'messages': state['messages']+[response]}
    
def tool_call(state: AgentState) -> AgentState:
    print("tool calling function")
    # print(state)
    tool_result = []
    for tool_call in state['messages'][-1].tool_calls:

        tool = tools_by_name[tool_call['name']]
        result = tool.invoke(tool_call['args'])

        tool_result.append(ToolMessage(content=result, tool_call_id=tool_call['id']))

    return {'messages': state['messages'] + tool_result}

def should_tool_node(state: AgentState):
    last_message = state['messages'][-1]
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tool_call"
    return 'end'
    

async def main():
    graph = StateGraph(AgentState)
    graph.add_node("executer", executer)
    graph.add_node("tool_call", tool_call)
    graph.add_edge(START, "executer")
    graph.add_conditional_edges("executer", should_tool_node, {"tool_call": "tool_call", 'end': END})
    graph.add_edge("tool_call", "executer")

    app = graph.compile()
    output = await app.ainvoke({"messages": ["add 6 +9"]})
    for result in output['messages']:
        print(result)
        print("\n")



if __name__ == "__main__":
    asyncio.run(main())
