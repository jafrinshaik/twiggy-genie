
import logging
import os

from dotenv import load_dotenv
from google import genai


load_dotenv()

logger = logging.getLogger(__name__)


class GeminiClient:
    """Handles communication with Google's Gemini API."""

    def __init__(self):

        self.api_key = os.getenv("GEMINI_API_KEY")

        self.model = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        )

        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY is missing from the .env file."
            )

        self.client = genai.Client(
            api_key=self.api_key
        )

    async def generate_text(self, prompt: str) -> str:
        """Generate a response using Gemini."""

        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        try:

            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=prompt
            )

            result = response.text

            if not result or not result.strip():
                raise RuntimeError(
                    "Gemini returned an empty response."
                )

            return result.strip()

        except Exception as error:

            logger.exception(
                "Gemini request failed. Model: %s",
                self.model
            )

            raise RuntimeError(
                "The AI assistant is temporarily unavailable."
            ) from error
