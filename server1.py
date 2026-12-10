
#from fastmcp import MCPServer
#import httpx
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("App")

#mcp = MCPServer("Parveens Research Server")

@mcp.prompt()
async def get_research_prompt(topic: str) -> str:
    """
    Get a research prompt for a given topic.
    """
    topic="what is ai"
    return f"Research the topic: {topic}"

if __name__ == "__main__":
    #mcp.run(transport="streamable-http", host="0.0.0.0", port=9000, json_response=True, stateless_http=True)
    #mcp.run(transport="sse", host="0.0.0.0", port=9000, sse_path="/events")
    mcp.run(transport="streamable-http", host="0.0.0.0", port=6000, json_response=True, stateless_http=True)

    #if __name__ == "__main__":
       
