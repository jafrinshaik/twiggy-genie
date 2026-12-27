import asyncio

from app.agent.gemini_client import GeminiClient


async def main():
    print("Testing Twiggy Genie Gemini client...")

    gemini = GeminiClient()

    response = await gemini.generate_text(
        "You are Twiggy Genie, an AI food ordering assistant. "
        "Introduce yourself in two short sentences."
    )

    print("\nGEMINI RESPONSE:")
    print(response)


if __name__ == "__main__":
    asyncio.run(main())