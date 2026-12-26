
import asyncio
import os

import mcp.client.streamable_http as s
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()

MCP_URL = "http://127.0.0.1:8001/mcp"
TOKEN = os.getenv("TWIGGY_TEST_TOKEN")

ORDER_ID = 5


async def main():

    if not TOKEN:
        print("TWIGGY_TEST_TOKEN is missing from .env")
        return

    headers = {
        "Authorization": f"Bearer {TOKEN}"
    }

    async with s.httpx2.AsyncClient(
        headers=headers,
        timeout=30.0
    ) as http_client:

        async with streamable_http_client(
            MCP_URL,
            http_client=http_client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                print("\nConnected to Twiggy MCP server!")

                # Step 1: Check order before cancellation
                print("\nChecking order before cancellation...")

                result = await session.call_tool(
                    "track_order",
                    {
                        "order_id": ORDER_ID
                    }
                )

                for content in result.content:
                    if hasattr(content, "text"):
                        print(content.text)

                if result.is_error:
                    print("\nCould not retrieve order.")
                    return

                # Step 2: Ask for confirmation
                choice = input(
                    f"\nCancel Order #{ORDER_ID}? Type YES to confirm: "
                ).strip().upper()

                if choice != "YES":
                    print("\nCancellation skipped.")
                    return

                # Step 3: Cancel order through MCP
                print("\nCancelling order...")

                result = await session.call_tool(
                    "cancel_order",
                    {
                        "order_id": ORDER_ID
                    }
                )

                print("\nCancel Order Response:")

                for content in result.content:
                    if hasattr(content, "text"):
                        print(content.text)

                if result.is_error:
                    print("\nCancellation failed.")
                    return

                # Step 4: Verify cancellation
                print("\nVerifying cancelled order...")

                result = await session.call_tool(
                    "track_order",
                    {
                        "order_id": ORDER_ID
                    }
                )

                print("\nFinal Order Status:")

                for content in result.content:
                    if hasattr(content, "text"):
                        print(content.text)

                print("\nCancellation test completed!")


if __name__ == "__main__":
    asyncio.run(main())
