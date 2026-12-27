
import asyncio
import os
import json

from app.agent.tool_executor import ToolExecutor


async def main():
    print("Testing Twiggy Genie AI Tool Executor...", flush=True)

    token = os.getenv("TWIGGY_ACCESS_TOKEN")

    if not token:
        print("JWT token not found.", flush=True)
        return

    print("JWT token detected.", flush=True)

    executor = ToolExecutor()

    user_message = "Show me vegetarian restaurants."

    print("\nCustomer:", user_message, flush=True)

    try:
        result = await executor.process_request(
            user_message=user_message,
            access_token=token
        )

        print("\nEXECUTION RESULT:", flush=True)
        print(json.dumps(result, indent=4, default=str))

    except Exception as error:
        print("\nERROR:", flush=True)
        print(type(error).__name__, str(error), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
