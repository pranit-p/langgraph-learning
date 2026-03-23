from langgraph.graph import StateGraph, START, END
from get_model import model
import os
from langgraph.graph.message import add_messages
from langchain.messages import ToolMessage
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, BaseMessage

from typing import TypedDict, Union, Annotated, Sequence
from langchain.tools import tool
from langgraph.prebuilt import ToolNode
from fastmcp.client.transports import StreamableHttpTransport

from langchain_mcp_adapters.client import MultiServerMCPClient

import asyncio


mcp_config = {
    "math": {
        "url": "http://localhost:8000/mcp",
        "transport": "streamable_http" 
    }
}

transport = StreamableHttpTransport(url="http://localhost:8000/mcp")

client = MultiServerMCPClient(mcp_config)

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]

cached_tools = None

async def get_tool():
    global cached_tools
    if cached_tools is None:
        cached_tools = await client.get_tools()
    return cached_tools


async def executer(state: AgentState) -> AgentState:

    mcp_tools = await get_tool()
    model_with_tool = model.bind_tools(mcp_tools)
    messages = state['messages']
    system_prompt = """
       When calling tools:
        - ALWAYS evaluate expressions yourself
        - ONLY pass final numeric values
        - Tool arguments must be valid JSON numbers
        - NEVER include mathematical expressions in tool calls
    """
    response = model_with_tool.invoke([system_prompt] + messages)
    return {'messages': state['messages']+[response]}
    
async def tool_call(state: AgentState) -> AgentState:

    tool_result = []
    mcp_tools = await get_tool()
    tool_node = ToolNode(mcp_tools)
    result = await tool_node.ainvoke(state['messages'])
    return {'messages': [*result]}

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
    
    output = await app.ainvoke({"messages": ["add 6 +9*989*7-35"]})
    for result in output['messages']:
        print(result)
        print("\n")



if __name__ == "__main__":
    asyncio.run(main())
