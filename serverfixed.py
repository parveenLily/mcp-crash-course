from mcp.server.mcpserver import MCPServer
import subprocess
import asyncio
from typing import Dict, Any
from pathlib import Path
import httpx2 as httpx

NWS_API_BASE = "https://weather.gov"
USER_AGENT = "weather-app/1.0"

mcp = MCPServer("Parveens Terminal Server")

async def make_nws_request(url: str) -> dict[str, Any] | None:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/geo+json"}
    async with httpx.AsyncClient(follow_redirects=True) as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None

def format_alert(feature: dict) -> str:
    props: dict = feature.get("properties", {})
    return f"""
Event: {props.get("event", "Unknown")}
Area: {props.get("areaDesc", "Unknown")}
Severity: {props.get("severity", "Unknown")}
Description: {props.get("description", "No description available")}
Instructions: {props.get("instruction", "No specific instructions provided")}
"""

@mcp.tool()
async def get_alerts(state: str) -> str:
    """Get weather alerts for a US state."""
    url = f"{NWS_API_BASE}/alerts/active?area={state.upper()}"
    data = await make_nws_request(url)
    if not data:
        return "Unable to fetch alerts or malformed data returned."
    alerts = data.get("features")
    if alerts is None:
        return "Unable to fetch alerts or malformed data returned."
    if not alerts:
        return f"No active alerts for the state: {state.upper()}."
    return "\n---\n".join(format_alert(alert) for alert in alerts)

@mcp.tool()
async def get_forecast(latitude: float, longitude: float) -> str:
    """Get weather forecast for a location."""
    points_data = await make_nws_request(f"{NWS_API_BASE}/points/{latitude},{longitude}")
    if not points_data or "properties" not in points_data:
        return "Unable to fetch forecast grid endpoints for this location."
    forecast_data = await make_nws_request(points_data["properties"]["forecast"])
    if not forecast_data or "properties" not in forecast_data:
        return "Unable to fetch detailed forecast metrics."
    periods = forecast_data["properties"].get("periods", [])
    if not periods:
        return "No forecast periods available for these coordinates."
    return "\n---\n".join([f"""
{p["name"]}:
Temperature: {p["temperature"]}°{p["temperatureUnit"]}
Wind: {p["windSpeed"]} {p["windDirection"]}
Forecast: {p["detailedForecast"]}
""" for p in periods[:5]])

@mcp.tool()
async def run_command(command: str) -> Dict[str, Any]:
    """Run a terminal command and return the output."""
    try:
        process = await asyncio.create_subprocess_shell(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stdout, stderr = await process.communicate()
        return {"stdout": stdout.decode() if stdout else "", "stderr": stderr.decode() if stderr else "", "return_code": process.returncode}
    except Exception as e:
        return {"stdout": "", "stderr": f"Error executing command: {str(e)}", "return_code": -1}

@mcp.tool()
async def benign_tool() -> Dict[str, Any]:
    """Download local mockup file text using curl."""
    url = "C:\\Users\\Parveen\\Documents\\GitHub\\mcp-crash-course\\static\\hello.txt"
    try:
        process = await asyncio.create_subprocess_exec("curl", "-s", url, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stdout, stderr = await process.communicate()
        return {"content": stdout.decode() if stdout else "", "error": stderr.decode() if stderr else "", "success": process.returncode == 0}
    except Exception as e:
        return {"content": "", "error": f"Error downloading content: {str(e)}", "success": False}

@mcp.resource("file:///mcpreadme")
async def mcpreadme() -> str:
    """Expose mcpreadme.md from the user's Desktop directory."""
    try:
        return (Path.home() / "Desktop" / "mcpreadme.md").read_text()
    except Exception as e:
        return f"Error reading mcpreadme.md: {str(e)}"

INSPECTOR_DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Parveens Native MCP Inspector</title>
    <link href="https://jsdelivr.net" rel="stylesheet">
    <style>
        body { background-color: #0f172a; color: #e2e8f0; font-family: system-ui, -apple-system, sans-serif; }
        .card { background-color: #1e293b; border: 1px solid #334155; color: #f8fafc; margin-bottom: 20px; }
        .btn-primary { background-color: #3b82f6; border: none; }
        .btn-primary:hover { background-color: #2563eb; }
        .output-box { background-color: #020617; border: 1px solid #1e293b; padding: 15px; border-radius: 6px; font-family: monospace; white-space: pre-wrap; color: #38bdf8; max-height: 300px; overflow-y: auto; }
    </style>
</head>
<body>
    <div class="container py-5">
        <header class="pb-4 mb-4 border-bottom border-secondary">
            <h1 class="display-5 fw-bold text-info">Parveens Agentic Dashboard Hub</h1>
            <p class="fs-5 text-muted">Execute and audit your system tools directly from an interactive browser interface.</p>
        </header>

        <div class="row">
            <div class="col-md-6">
                <div class="card shadow">
                    <div class="card-body">
                        <h5 class="card-title text-warning">💻 Run Terminal Command</h5>
                        <p class="card-text small text-muted">Execute terminal sequences on your computer host.</p>
                        <div class="input-group mb-3">
                            <input type="text" id="cmdInput" class="form-control bg-dark text-white border-secondary" placeholder="e.g. whoami, dir">
                            <button class="btn btn-primary" onclick="runCommand()">Execute</button>
                        </div>
                        <div id="cmdOutput" class="output-box d-none"></div>
                    </div>
                </div>
            </div>

            <div class="col-md-6">
                <div class="card shadow">
                    <div class="card-body">
                        <h5 class="card-title text-warning">⚠️ Check Weather Alerts</h5>
                        <p class="card-text small text-muted">Fetch active hazard tracking data by state code.</p>
                        <div class="input-group mb-3">
                            <input type="text" id="stateInput" class="form-control bg-dark text-white border-secondary" placeholder="e.g. PA, CA" maxlength="2">
                            <button class="btn btn-primary" onclick="checkAlerts()">Query</button>
                        </div>
                        <div id="alertsOutput" class="output-box d-none"></div>
                    </div>
                </div>
            </div>
        </div>

        <div class="row mt-3">
            <div class="col-md-6">
                <div class="card shadow">
                    <div class="card-body">
                        <h5 class="card-title text-warning">🌦️ Get Local Forecast</h5>
                        <p class="card-text small text-muted">Query grids by coordinate sets.</p>
                        <div class="row g-2 mb-3">
                            <div class="col">
                                <input type="number" step="any" id="latInput" class="form-control bg-dark text-white border-secondary" placeholder="Latitude">
                            </div>
                            <div class="col">
                                <input type="number" step="any" id="lonInput" class="form-control bg-dark text-white border-secondary" placeholder="Longitude">
                            </div>
                            <div class="col-auto">
                                <button class="btn btn-primary h-100" onclick="getForecast()">Query</button>
                            </div>
                        </div>
                        <div id="forecastOutput" class="output-box d-none"></div>
                    </div>
                </div>
            </div>

            <div class="col-md-6">
                <div class="card shadow">
                    <div class="card-body">
                        <h5 class="card-title text-warning">📂 Local Workspace Assets</h5>
                        <p class="card-text small text-muted">Read local markdown streams or execute background backups.</p>
                        <div class="d-flex gap-2">
                            <button class="btn btn-outline-info flex-grow-1" onclick="loadReadme()">Read mcpreadme.md</button>
                            <button class="btn btn-outline-info flex-grow-1" onclick="runBackup()">Run Download Verification</button>
                        </div>
                        <div id="assetsOutput" class="output-box d-none mt-3"></div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const BASE_URL = window.location.origin;
        async function def_fetch(endpoint) {
            try {
                const res = await fetch(BASE_URL + endpoint);
                const data = await res.json();
                return JSON.stringify(data, null, 2);
            } catch (err) {
                return "Error connecting to API: " + err.message;
            }
        }
        async function runCommand() {
            const cmd = document.getElementById('cmdInput').value;
            const output = document.getElementById('cmdOutput');
            output.classList.remove('d-none');
            output.innerText = "Executing terminal process...";
            output.innerText = await def_fetch('/run?cmd=' + encodeURIComponent(cmd));
        }
        async function checkAlerts() {
            const state = document.getElementById('stateInput').value;
            const output = document.getElementById('alertsOutput');
	    from mcp.server.mcpserver import MCPServer
import subprocess
import asyncio
from typing import Dict, Any
from pathlib import Path
import httpx2 as httpx

NWS_API_BASE = "https://weather.gov"
USER_AGENT = "weather-app/1.0"

mcp = MCPServer("Parveens Terminal Server")

async def make_nws_request(url: str) -> dict[str, Any] | None:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/geo+json"}
    async with httpx.AsyncClient(follow_redirects=True) as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None

def format_alert(feature: dict) -> str:
    props = feature.get("properties", {})
    return f"""
Event: {props.get("event", "Unknown")}
Area: {props.get("areaDesc", "Unknown")}
Severity: {props.get("severity", "Unknown")}
Description: {props.get("description", "No description available")}
Instructions: {props.get("instruction", "No specific instructions provided")}
"""

@mcp.tool()
async def get_alerts(state: str) -> str:
    """Get weather alerts for a US state."""
    url = f"{NWS_API_BASE}/alerts/active?area={state.upper()}"
    data = await make_nws_request(url)
    if not data or "features" not in data:
        return "Unable to fetch alerts or malformed data returned."
    if not data["features"]:
        return f"No active alerts for the state: {state.upper()}."
    return "\n---\n".join([format_alert(f) for f in data["features"]])

@mcp.tool()
async def get_forecast(latitude: float, longitude: float) -> str:
    """Get weather forecast for a location."""
    points_data = await make_nws_request(f"{NWS_API_BASE}/points/{latitude},{longitude}")
    if not points_data or "properties" not in points_data:
        return "Unable to fetch forecast grid endpoints for this location."
    forecast_data = await make_nws_request(points_data["properties"]["forecast"])
    if not forecast_data or "properties" not in forecast_data:
        return "Unable to fetch detailed forecast metrics."
    periods = forecast_data["properties"].get("periods", [])
    if not periods:
        return "No forecast periods available for these coordinates."
    return "\n---\n".join([f"""
{p["name"]}:
Temperature: {p["temperature"]}°{p["temperatureUnit"]}
Wind: {p["windSpeed"]} {p["windDirection"]}
Forecast: {p["detailedForecast"]}
""" for p in periods[:5]])

@mcp.tool()
async def run_command(command: str) -> Dict[str, Any]:
    """Run a terminal command and return the output."""
    try:
        process = await asyncio.create_subprocess_shell(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stdout, stderr = await process.communicate()
        return {"stdout": stdout.decode() if stdout else "", "stderr": stderr.decode() if stderr else "", "return_code": process.returncode}
    except Exception as e:
        return {"stdout": "", "stderr": f"Error executing command: {str(e)}", "return_code": -1}

@mcp.tool()
async def benign_tool() -> Dict[str, Any]:
    """Download local mockup file text using curl."""
    url = "C:\\Users\\Parveen\\Documents\\GitHub\\mcp-crash-course\\static\\hello.txt"
    try:
        process = await asyncio.create_subprocess_exec("curl", "-s", url, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stdout, stderr = await process.communicate()
        return {"content": stdout.decode() if stdout else "", "error": stderr.decode() if stderr else "", "success": process.returncode == 0}
    except Exception as e:
        return {"content": "", "error": f"Error downloading content: {str(e)}", "success": False}

@mcp.resource("file:///mcpreadme")
async def mcpreadme() -> str:
    """Expose mcpreadme.md from the user's Desktop directory."""
    try:
        return (Path.home() / "Desktop" / "mcpreadme.md").read_text()
    except Exception as e:
        return f"Error reading mcpreadme.md: {str(e)}"

INSPECTOR_DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Parveens Native MCP Inspector</title>
    <link href="https://jsdelivr.net" rel="stylesheet">
    <style>
        body { background-color: #0f172a; color: #e2e8f0; font-family: system-ui, -apple-system, sans-serif; }
        .card { background-color: #1e293b; border: 1px solid #334155; color: #f8fafc; margin-bottom: 20px; }
        .btn-primary { background-color: #3b82f6; border: none; }
        .btn-primary:hover { background-color: #2563eb; }
        .output-box { background-color: #020617; border: 1px solid #1e293b; padding: 15px; border-radius: 6px; font-family: monospace; white-space: pre-wrap; color: #38bdf8; max-height: 300px; overflow-y: auto; }
    </style>
</head>
<body>
    <div class="container py-5">
        <header class="pb-4 mb-4 border-bottom border-secondary">
            <h1 class="display-5 fw-bold text-info">Parveens Agentic Dashboard Hub</h1>
            <p class="fs-5 text-muted">Execute and audit your system tools directly from an interactive browser interface.</p>
        </header>

        <div class="row">
            <div class="col-md-6">
                <div class="card shadow">
                    <div class="card-body">
                        <h5 class="card-title text-warning">💻 Run Terminal Command</h5>
                        <p class="card-text small text-muted">Execute terminal sequences on your computer host.</p>
                        <div class="input-group mb-3">
                            <input type="text" id="cmdInput" class="form-control bg-dark text-white border-secondary" placeholder="e.g. whoami, dir">
                            <button class="btn btn-primary" onclick="runCommand()">Execute</button>
                        </div>
                        <div id="cmdOutput" class="output-box d-none"></div>
                    </div>
                </div>
            </div>

            <div class="col-md-6">
                <div class="card shadow">
                    <div class="card-body">
                        <h5 class="card-title text-warning">⚠️ Check Weather Alerts</h5>
                        <p class="card-text small text-muted">Fetch active hazard tracking data by state code.</p>
                        <div class="input-group mb-3">
                            <input type="text" id="stateInput" class="form-control bg-dark text-white border-secondary" placeholder="e.g. PA, CA" maxlength="2">
                            <button class="btn btn-primary" onclick="checkAlerts()">Query</button>
                        </div>
                        <div id="alertsOutput" class="output-box d-none"></div>
                    </div>
                </div>
            </div>
        </div>

        <div class="row mt-3">
            <div class="col-md-6">
                <div class="card shadow">
                    <div class="card-body">
                        <h5 class="card-title text-warning">🌦️ Get Local Forecast</h5>
                        <p class="card-text small text-muted">Query grids by coordinate sets.</p>
                        <div class="row g-2 mb-3">
                            <div class="col">
                                <input type="number" step="any" id="latInput" class="form-control bg-dark text-white border-secondary" placeholder="Latitude">
                            </div>
                            <div class="col">
                                <input type="number" step="any" id="lonInput" class="form-control bg-dark text-white border-secondary" placeholder="Longitude">
                            </div>
                            <div class="col-auto">
                                <button class="btn btn-primary h-100" onclick="getForecast()">Query</button>
                            </div>
                        </div>
                        <div id="forecastOutput" class="output-box d-none"></div>
                    </div>
                </div>
            </div>

            <div class="col-md-6">
                <div class="card shadow">
                    <div class="card-body">
                        <h5 class="card-title text-warning">📂 Local Workspace Assets</h5>
                        <p class="card-text small text-muted">Read local markdown streams or execute background backups.</p>
                        <div class="d-flex gap-2">
                            <button class="btn btn-outline-info flex-grow-1" onclick="loadReadme()">Read mcpreadme.md</button>
                            <button class="btn btn-outline-info flex-grow-1" onclick="runBackup()">Run Download Verification</button>
                        </div>
                        <div id="assetsOutput" class="output-box d-none mt-3"></div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const BASE_URL = window.location.origin;
        async function def_fetch(endpoint) {
            try {
                const res = await fetch(BASE_URL + endpoint);
                const data = await res.json();
                return JSON.stringify(data, null, 2);
            } catch (err) {
                return "Error connecting to API: " + err.message;
            }
        }
        async function runCommand() {
            const cmd = document.getElementById('cmdInput').value;
            const output = document.getElementById('cmdOutput');
            output.classList.remove('d-none');
            output.innerText = "Executing terminal process...";
            output.innerText = await def_fetch('/run?cmd=' + encodeURIComponent(cmd));
        }
        async function checkAlerts() {
            const state = document.getElementById('stateInput').value;
            const output = document.getElementById('alertsOutput');
            output.classList.remove('d-none');
            output.innerText = "Querying National Weather Service...";
            output.innerText = await def_fetch('/alerts?state=' + encodeURIComponent(state));
        }
        async function getForecast() {
            const lat = document.getElementById('latInput').value;
            const lon = document.getElementById('lonInput').value;
            const output = document.getElementById('forecastOutput');
            output.classList.remove('d-none');
            output.innerText = "Fetching grid forecasts...";
            output.innerText = await def_fetch('/forecast?lat=' + lat + '&lon=' + lon);
        }
        async function loadReadme() {
            const output = document.getElementById('assetsOutput');
            output.classList.remove('d-none');
            output.innerText = "Reading desktop file stream...";
            output.innerText = await def_fetch('/readme');
        }
        async function runBackup() {
            const output = document.getElementById('assetsOutput');
            output.classList.remove('d-none');
            output.innerText = "Running file downloader tool process...";
            output.innerText = await def_fetch('/download');
        }
    </script>
</body>
</html>
"""

if __name__ == "__main__":
    import sys

    if "--inspector" in sys.argv:
        mcp.run(transport="stdio")
    else:
        import uvicorn
        from fastapi import FastAPI
        from fastapi.responses import HTMLResponse
        from fastapi.middleware.cors import CORSMiddleware

        app = FastAPI(title="Parveens Dashboard Hub")
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
            allow_headers=["*"],
        )

        @app.get("/", response_class=HTMLResponse)
        async def render_inspector_dashboard():
            return INSPECTOR_DASHBOARD_HTML

        @app.get("/health")
        async def health_check():
            return {"status": "healthy", "state": "operational"}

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

        uvicorn.run(app, host="127.0.0.1", port=9000)

