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
from langgraph.types import Command, interrupt
from langchain.agents.middleware import HumanInTheLoopMiddleware 
from langgraph.checkpoint.memory import InMemorySaver 
import asyncio


mcp_config = {
    "math": {
        "url": "http://localhost:8000/mcp",
        "transport": "streamable_http" 
    }
}


feedback_required_tool = ['web_search']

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
        You are an assistant.
        Use available tools when calculations are required.
        when ask something different, always use web search tool for searching on internet
        Always call a tool for math operations.    
    """
    response = model_with_tool.invoke([SystemMessage(content=system_prompt)] + messages)
    return {'messages': state['messages']+[response]}
    
async def tool_call(state: AgentState) -> AgentState:
    print('\ntoolcalling\n')
    last_message = state['messages'][-1]
    for tools_call in last_message.tool_calls:
        print(tools_call['name'])
        print(feedback_required_tool)
        if tools_call['name'] in feedback_required_tool:
            print(tools_call['name'])
            print(feedback_required_tool)
            human_review = interrupt(
                {
                    "question": "Are you sure?",
                    # Surface tool calls for review
                    "tool_call": tool_call,
                }
            )
            review_action = human_review["action"]
            review_data = human_review.get("data")
            # if approved, call the tool
            if review_action == "continue":
                tool_result = []
                mcp_tools = await get_tool()
                tool_node = ToolNode(mcp_tools)
                result = await tool_node.ainvoke(state['messages'])
                return {
                    "messages": [*result]
                }
            else:
                return Command(goto="executer")
        else:
            tool_result = []
            mcp_tools = await get_tool()
            tool_node = ToolNode(mcp_tools)
            result = await tool_node.ainvoke(state['messages'])
            return {
                "messages": [*result]
            }
            



def is_it_special_node(state:AgentState):
    pass

def feedback(state: AgentState):
    pass


def is_negative_feedback(state: AgentState):
    pass



def should_tool_node(state: AgentState):
    last_message = state['messages'][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tool_call"
    return 'end'
    

async def main():
    graph = StateGraph(AgentState)
    graph.add_node("executer", executer)
    graph.add_node("tool_call", tool_call)
    # graph.add_node("feedback", feedback)
    graph.add_edge(START, "executer")
    graph.add_conditional_edges("executer", should_tool_node, {"tool_call": "tool_call", 'end': END})
    # graph.add_conditional_edges("tool_call", is_it_special_node, {"feedback": "feedback" })
    # graph.add_conditional_edges("feedback", is_negative_feedback, {"executer": "executer" })
    
    # graph.add_edge("feedback", "tool_call")
    graph.add_edge("tool_call", "executer")
    

    app = graph.compile()
    
    output = await app.ainvoke({"messages": ["what is use of AI?"]})
    # print(output)
    for result in output['messages']:
        print(result)
        print("\n")



if __name__ == "__main__":
    asyncio.run(main())
