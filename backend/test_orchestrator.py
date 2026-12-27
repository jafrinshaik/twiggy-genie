
import asyncio
import os
import json

from app.agent.orchestrator import TwiggyOrchestrator


async def main():

    print("Testing Twiggy Genie AI Orchestrator...")

    token = os.getenv("TWIGGY_ACCESS_TOKEN")

    if not token:
        print("JWT token not found.")
        return

    orchestrator = TwiggyOrchestrator()

    user_message = "Show me vegetarian restaurants."

    print("\nCustomer:", user_message)

    try:
        response = await orchestrator.chat(
            user_message=user_message,
            access_token=token
        )

        print("\nTWIGGY GENIE RESPONSE:")
        print(response["reply"])

        print("\nTOOL USED:")
        print(response["tool_used"])

    except Exception as error:
        print("\nERROR:")
        print(type(error).__name__, str(error))


if __name__ == "__main__":
    asyncio.run(main())
