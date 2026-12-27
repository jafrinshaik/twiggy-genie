
import json
import os
from contextlib import asynccontextmanager
from typing import Any

import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://127.0.0.1:8001/mcp"
)


@asynccontextmanager
async def get_mcp_session(access_token: str):
    """Connect to Twiggy Genie MCP using JWT authentication."""

    if not access_token:
        raise ValueError("JWT access token is required.")

    headers = {
        "Authorization": f"Bearer {access_token}"
    }

    async with httpx.AsyncClient(
        headers=headers,
        timeout=30.0
    ) as http_client:

        async with streamable_http_client(
            MCP_SERVER_URL,
            http_client=http_client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                yield session


async def discover_tools(access_token: str) -> list[dict]:
    """Discover tools dynamically from the MCP server."""

    async with get_mcp_session(access_token) as session:

        response = await session.list_tools()

        discovered_tools = []

        for tool in response.tools:

            input_schema = getattr(
                tool,
                "inputSchema",
                None
            )

            if input_schema is None:
                input_schema = getattr(
                    tool,
                    "input_schema",
                    {}
                )

            discovered_tools.append({
                "name": tool.name,
                "description": tool.description or "",
                "input_schema": input_schema or {}
            })

        return discovered_tools


async def execute_tool(
    access_token: str,
    tool_name: str,
    arguments: dict[str, Any]
) -> dict:
    """Validate and execute an MCP tool."""

    async with get_mcp_session(access_token) as session:

        response = await session.list_tools()

        allowed_tools = {
            tool.name for tool in response.tools
        }

        if tool_name not in allowed_tools:
            raise ValueError(
                f"Unknown MCP tool: {tool_name}"
            )

        result = await session.call_tool(
            tool_name,
            arguments=arguments
        )

        is_error = getattr(
            result,
            "isError",
            getattr(result, "is_error", False)
        )

        if is_error:
            raise RuntimeError(
                f"MCP execution failed for {tool_name}"
            )

        structured = getattr(
            result,
            "structuredContent",
            getattr(result, "structured_content", None)
        )

        if structured is not None:
            return structured

        text_parts = [
            item.text
            for item in (result.content or [])
            if hasattr(item, "text")
        ]

        if len(text_parts) == 1:

            try:
                return json.loads(text_parts[0])

            except json.JSONDecodeError:
                return {
                    "message": text_parts[0]
                }

        return {
            "content": text_parts
        }
