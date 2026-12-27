
import asyncio
import os
import traceback

from app.agent.mcp_client import discover_tools


async def main():

    print("Starting Twiggy Genie MCP test...")

    token = os.getenv("TWIGGY_ACCESS_TOKEN")

    if not token:
        print("JWT token not found.")
        return

    print("JWT token detected.")
    print("Connecting to Twiggy Genie MCP...")

    try:

        tools = await discover_tools(token)

        print("\nMCP CONNECTION SUCCESSFUL!")
        print(f"Total tools discovered: {len(tools)}")

        for index, tool in enumerate(tools, start=1):

            print(f"\n{index}. Tool: {tool['name']}")
            print(f"Description: {tool['description']}")

    except Exception as error:

        print("\nMCP CONNECTION FAILED!")

        traceback.print_exception(
            type(error),
            error,
            error.__traceback__
        )


if __name__ == "__main__":
    asyncio.run(main())
