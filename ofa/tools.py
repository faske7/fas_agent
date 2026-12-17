"""The MCP server is local to the agent. No shell or file paths are exposed."""
import math
from typing import Literal

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.shared.memory import create_connected_server_and_client_session
from pydantic import BaseModel, ConfigDict, Field

server = FastMCP("ofa")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Status(Strict):
    server: Literal["demo-vps"]


class Calc(Strict):
    operation: Literal["add", "subtract", "multiply", "divide"]
    a: float
    b: float


class Weather(Strict):
    city: str = Field(min_length=1, max_length=80, pattern=r"^[\p{L} .'-]+$")


class Note(Strict):
    text: str = Field(min_length=1, max_length=400)


@server.tool()
def get_server_status(server: Literal["demo-vps"]) -> dict[str, float | str | bool]:
    """Synthetic fixture. This tool never reads a real server."""
    return {"server": server, "ram_total": 16, "ram_used": 10, "demo": True}


@server.tool()
def calculator(operation: str, a: float, b: float) -> dict[str, float | str | bool]:
    call = Calc(operation=operation, a=a, b=b)
    value = {"add": lambda: a+b, "subtract": lambda: a-b,
             "multiply": lambda: a*b, "divide": lambda: a/b}[call.operation]()
    if not math.isfinite(value):
        raise ValueError("non-finite result")
    return {"result": value}


@server.tool()
async def get_weather(city: str) -> dict[str, float | str | bool]:
    """Current temperature from Open-Meteo."""
    async with httpx.AsyncClient(timeout=6) as client:
        geo = await client.get("https://geocoding-api.open-meteo.com/v1/search",
                               params={"name": Weather(city=city).city, "count": 1})
        place = geo.raise_for_status().json()["results"][0]
        response = await client.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": place["latitude"], "longitude": place["longitude"],
            "current": "temperature_2m"})
        current = response.raise_for_status().json()["current"]
        return {"city": city, "temperature_c": float(current["temperature_2m"])}


async def execute(name, args):
    async with create_connected_server_and_client_session(server) as client:
        result = await client.call_tool(name, args)
        if result.isError or not isinstance(result.structuredContent, dict):
            raise ValueError("tool failure")
        return result.structuredContent


# The write handler lives behind explicit user approval in the engine.
REGISTRY = {"get_server_status": Status, "calculator": Calc,
            "get_weather": Weather, "save_note": Note}
