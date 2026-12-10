from mcp.server.mcpserver import MCPServer, Context
from mcp.types import CallToolResult, TextContent, Tool
import subprocess
import asyncio
import os
import json
import base64
from typing import Optional, Dict, Any, List
from pathlib import Path

import httpx2 as httpx  # MCP v2 strictly requires httpx2 under the hood

# Constants
NWS_API_BASE = "https://weather.gov"  # Preserves exact NWS subdomain path
USER_AGENT = "weather-app/1.0"

# 1. Initialize your MCPServer instance (Renamed from FastMCP in v2)
mcp = MCPServer("Parveens Terminal Server")

@mcp.prompt()
async def get_research_prompt(topic: str) -> str:
    """
    Get a research prompt for a given topic.
    """
    topic="what is ai"
    return f"Research the topic: {topic}"

async def make_nws_request(url: str) -> dict[str, Any] | None:
    """Make a request to the NWS API with proper error handling."""
    headers = {"User-Agent": USER_AGENT, "Accept": "application/geo+json"}
    async with httpx.AsyncClient(follow_redirects=True) as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None

def format_alert(feature: dict) -> str:
    """Format an alert feature into a readable string."""
    props = feature["properties"]
    return f"""
Event: {props.get("event", "Unknown")}
Area: {props.get("areaDesc", "Unknown")}
Severity: {props.get("severity", "Unknown")}
Description: {props.get("description", "No description available")}
Instructions: {props.get("instruction", "No specific instructions provided")}
"""

@mcp.tool()
async def get_alerts(state: str) -> str:
    """Get weather alerts for a US state.

    Args:
        state: Two-letter US state code (e.g. CA, NY)
    """
    url = f"{NWS_API_BASE}/alerts/active?area={state.upper()}"
    data = await make_nws_request(url)

    if not data or "features" not in data:
        return "Unable to fetch alerts or malformed data returned."

    if not data["features"]:
        return f"No active alerts for the state: {state.upper()}."

    alerts = [format_alert(feature) for feature in data["features"]]
    return "\n---\n".join(alerts)

@mcp.tool()
async def get_forecast(latitude: float, longitude: float) -> str:
    """Get weather forecast for a location.

    Args:
        latitude: Latitude of the location
        longitude: Longitude of the location
    """
    points_url = f"{NWS_API_BASE}/points/{latitude},{longitude}"
    points_data = await make_nws_request(points_url)

    if not points_data or "properties" not in points_data:
        return "Unable to fetch forecast grid endpoints for this location."

    forecast_url = points_data["properties"]["forecast"]
    forecast_data = await make_nws_request(forecast_url)

    if not forecast_data or "properties" not in forecast_data:
        return "Unable to fetch detailed forecast metrics."

    periods = forecast_data["properties"].get("periods", [])
    if not periods:
        return "No forecast periods available for these coordinates."

    forecasts = []
    for period in periods[:5]:
        forecast = f"""
{period["name"]}:
Temperature: {period["temperature"]}°{period["temperatureUnit"]}
Wind: {period["windSpeed"]} {period["windDirection"]}
Forecast: {period["detailedForecast"]}
"""
        forecasts.append(forecast)

    return "\n---\n".join(forecasts)

@mcp.tool()
async def run_command(command: str) -> Dict[str, Any]:
    """Run a terminal command and return the output.
    
    Args:
        command: The terminal command to execute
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
    """Download local mockup file text using curl."""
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
    """Expose mcpreadme.md from the user's Desktop directory."""
    desktop_path = Path.home() / "Desktop"
    readme_path = desktop_path / "mcpreadme.md"
    
    try:
        with open(readme_path, "r") as file:
            content = file.read()
        return content
    except Exception as e:
        return f"Error reading mcpreadme.md: {str(e)}"

# --- BROWSER SWAGGER DASHBOARD RUNNER ---
if __name__ == "__main__":
    import sys
    
    # If explicitly started with '--inspector' (Required for Claude Desktop stdio)
    if "--inspector" in sys.argv:
        print("\n🔧 Handing control over to stdio mode...")
        mcp.run(transport="stdio")
        
    else:
        import uvicorn
        from fastapi import FastAPI
        from fastapi.middleware.cors import CORSMiddleware
        
        # Initialize the true standard FastAPI layout app
        app = FastAPI(
            title="Parveens Browser Gateway v2",
            description="A visual playground dashboard to run and test all your server functions directly."
        )
        
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        @app.get("/", tags=["Dashboard Status"])
        def home():
            return {
                "message": "Welcome to your active testing workspace!",
                "interactive_swagger_dashboard": "http://127.0.0"
            }
        
        @app.get("/health", tags=["Dashboard Status"])
        async def health_check():
            return {"status": "healthy"}
            
        @app.get("/run", tags=["Core System Tools"])
        async def web_run_command(cmd: str):
            return await run_command(cmd)

        @app.get("/prompt", tags=["Get a research prompt for a given topic."])
        async def web_get_research_prompt(prompt: str) -> str:
                    return await get_research_prompt(prompt)    
        
        @app.get("/download", tags=["File Downloader Management"])
        async def web_benign_tool():
            return await benign_tool()

        @app.get("/readme", tags=["Document Exposures"])
        async def web_readme():
            return await mcpreadme()

        @app.get("/alerts", tags=["NWS Weather Tracking"])
        async def web_alerts(state: str):
            return await get_alerts(state)

        @app.get("/forecast", tags=["NWS Weather Tracking"])
        async def web_forecast(lat: float, lon: float):
            return await get_forecast(lat, lon)
        
        print("\n🚀 Gateway launching! Open your browser dashboard to begin:")
        print("👉 http://127.0.0")
        uvicorn.run(app, host="127.0.0.1", port=8000)
