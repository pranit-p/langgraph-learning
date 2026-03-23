from fastmcp import FastMCP, Context
from contextlib import asynccontextmanager
from typing import AsyncIterator
import json
from typing import Dict, List, Optional, Any


from duckduckgo_search import DDGS


# Initialize the MCP server with a title

mcp = FastMCP("strava")
#mcp = FastMCP("strava", stateless_http=True)

# Math Tools
@mcp.tool(description="Add two numbers")
def add(a: float, b: float) -> float:
    """Add two numbers together."""
    return a + b

@mcp.tool(description="Subtract second number from first")
def subtract(a: float, b: float) -> float:
    """Subtract b from a."""
    return a - b

@mcp.tool(description="Multiply two numbers")
def multiply(a: float, b: float) -> float:
    """Multiply two numbers together."""
    return a * b

@mcp.tool(description="Divide first number by second")
def divide(a: float, b: float) -> float:
    """Divide a by b."""
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b


@mcp.tool(description="Search the web and return top results.")
def web_search(query: str, max_results: int = 5) -> list[dict]:
    """
    Search the web and return top results.
    """
    results = []
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=max_results):
            results.append({
                "title": r.get("title"),
                "url": r.get("href"),
                "snippet": r.get("body"),
            })
    return results



if __name__ == "__main__":
    # FastMCP.run() doesn't accept host and port directly
    mcp.run(
        transport='streamable-http',
        stateless_http=True, 
        host="0.0.0.0", 
        port=8000
    )
