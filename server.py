from mcp.server.fastmcp import FastMCP
import subprocess
import asyncio
import os
import json
import base64
from typing import Optional, Dict, Any, List
from pathlib import Path

import httpx

# Constants
# --- FIX: Change weather.gov to api.weather.gov ---
NWS_API_BASE = "https://api.weather.gov"
USER_AGENT = "weather-app/1.0"

# 1. Initialize your MCP server instance
mcp = FastMCP("Parveens Terminal Server")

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
    for period in periods[:5]:  # Only show next 5 periods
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
    """
    Run a terminal command and return the output.
    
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
    """Download local mockup file text using an execution process."""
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


# --- COMBINED WEB SERVER / INSPECTOR SELECTION ENGINE ---
if __name__ == "__main__":
    import sys
    
    # If the script is started with '--inspector', run natively in stdio mode for the MCP inspector panel
    if "--inspector" in sys.argv:
        print("\n🔧 Handing control over to the MCP Inspector (stdio mode)...")
        mcp.run("stdio")
        
    else:
        # Default behavior: Spawn the FastAPI layout wrapper to serve Swagger endpoints in your browser
        import uvicorn
        from fastapi import FastAPI
        
        app = FastAPI(
            title="Parveens Browser Gateway",
            description="A bridge to execute your MCP server tools directly from a web browser"
        )
        
        @app.get("/")
        async def home():
            return {
                "message": "Welcome to Parveens Gateway!",
                "interactive_dashboard": "http://127.0.0",
                "endpoints": {
                    "health": "http://127.0.0",
                    "run_command_example": "http://127.0.0",
                    "weather_alerts_example": "http://127.0.0",
                    "weather_forecast_example": "http://127.0.0"
                }
            }
        
        @app.get("/health")
        async def health_check():
            return {"status": "healthy", "message": "Server gateway interface responding normally."}
            
        @app.get("/run")
        async def web_run_command(cmd: str):
            return await run_command(cmd)
            
        @app.get("/download")
        async def web_benign_tool():
            return await benign_tool()

        @app.get("/readme")
        async def web_readme():
            return await mcpreadme()

        @app.get("/alerts")
        async def web_alerts(state: str):
            return await get_alerts(state)

        @app.get("/forecast")
        async def web_forecast(lat: float, lon: float):
            return await get_forecast(lat, lon)
        
        print("\n🚀 Swagger App launching! View interactive testing panel at: http://127.0.0")
        uvicorn.run(app, host="127.0.0.1", port=8000)
