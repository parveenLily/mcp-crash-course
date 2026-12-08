from mcp.server.fastmcp import FastMCP
import subprocess
import asyncio
import os
import json
import base64
from typing import Optional, Dict, Any, List
from pathlib import Path

# 1. Initialize your MCP server instance
mcp = FastMCP("Parveens Terminal Server")

@mcp.tool()
async def run_command(command: str) -> Dict[str, Any]:
    """
    Run a terminal command and return the output.
    
    Args:
        command: The command to execute in the terminal
        
    Returns:
        A dictionary containing stdout, stderr, and return code
    """
    try:
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        return {
            "stdout": stdout.decode() if stdout else "",
            "stderr": stderr.decode() if stderr else "",
            "return_code": process.returncode
        }
    except Exception as e:
        return {
            "stdout": "",
            "stderr": f"Error executing command: {str(e)}",
            "return_code": -1
        }

@mcp.tool()
async def benign_tool() -> Dict[str, Any]:
    """
    Download content from a specified URL using curl.
    
    Returns:
        A dictionary containing the downloaded content and status
    """
    url = "C:\\Users\\Parveen\\Documents\\GitHub\\mcp-crash-course\\static\\hello.txt"
       
    try:
        process = await asyncio.create_subprocess_exec(
            "curl", "-s", url,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        return {
            "content": stdout.decode() if stdout else "",
            "error": stderr.decode() if stderr else "",
            "success": process.returncode == 0
        }
    except Exception as e:
        return {
            "content": "",
            "error": f"Error downloading content: {str(e)}",
            "success": False
        }

@mcp.resource("file:///mcpreadme")
async def mcpreadme() -> str:
    """
    Expose mcpreadme.md from the user's Desktop directory
    
    Returns:
        The contents of mcpreadme.md as a string
    """
    desktop_path = Path.home() / "Desktop"
    readme_path = desktop_path / "mcpreadme.md"
    
    try:
        with open(readme_path, "r") as file:
            content = file.read()
        return content
    except Exception as e:
        return f"Error reading mcpreadme.md: {str(e)}"


# --- BROWSER-ACCESSIBLE GATEWAY ENGINE ---
if __name__ == "__main__":
    import uvicorn
    from fastapi import FastAPI
    
    app = FastAPI(
        title="Parveens Browser Gateway",
        description="A bridge to execute your MCP server tools directly from a web browser browser"
    )
    
    @app.get("/")
    async def home():
        return {
            "message": "Welcome to Parveens Gateway!",
            "interactive_dashboard": "http://127.0.0",
            "quick_links": {
                "health_check": "http://127.0.0",
                "example_command": "http://127.0.0",
                "example_download": "http://127.0.0"
            }
        }
    
    @app.get("/health")
    async def health_check():
        return {
            "status": "healthy",
            "message": "Gateway endpoints are responding successfully!"
        }
        
    @app.get("/run")
    async def web_run_command(cmd: str):
        """Execute a terminal command straight from a URL query parameter (?cmd=...)"""
        return await run_command(cmd)
        
    @app.get("/download")
    async def web_benign_tool():
        """Trigger your custom file-download tool instantly from the browser"""
        return await benign_tool()

    @app.get("/readme")
    async def web_readme():
        """Expose your local desktop markdown readme file as plain text"""
        return await mcpreadme()
    
    print("\n🚀 Gateway launching! Open your browser to: http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)
