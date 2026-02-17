"""Joke tool for MCP chat application.

This tool fetches real jokes from the official-joke-api.appspot.com API.
Supports category filtering and random jokes from any category.
"""

import logging
from typing import Any

import httpx
from app.tools.base import BaseTool

logger = logging.getLogger(__name__)

# Available joke categories from the official joke API
JOKE_CATEGORIES = ["Programming", "Miscellaneous", "Dark", "Pun", "Spooky", "Christmas"]


class JokeTool(BaseTool):
    """Fetch jokes from the official-joke-api.appspot.com API.

    This tool supports category-specific jokes or random jokes from any category.
    """

    @property
    def name(self) -> str:
        """Tool name."""
        return "get_joke"

    @property
    def description(self) -> str:
        """Tool description."""
        return (
            "Fetch a random joke. Supports specific categories: Programming, "
            "Miscellaneous, Dark, Pun, Spooky, Christmas. If no category is specified, "
            "returns a random joke from any category."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        """JSON Schema for tool input parameters."""
        return {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": (
                        f"Joke category. Available options: {', '.join(JOKE_CATEGORIES)}. "
                        "If not specified, returns a random joke from any category."
                    ),
                    "enum": JOKE_CATEGORIES,
                }
            },
            "required": [],
        }

    @property
    def requires_approval(self) -> bool:
        """This tool does not require human approval."""
        return False

    async def execute(self, category: str | None = None, **kwargs: Any) -> dict[str, Any]:
        """Fetch a joke from the official joke API.

        Args:
            category: Optional category filter. If None, fetches random joke.

        Returns:
            Joke data with setup and punchline
        """
        # Determine the API endpoint based on category
        if category and category in JOKE_CATEGORIES:
            url = f"https://official-joke-api.appspot.com/jokes/{category.lower()}/random"
            logger.info(f"Fetching joke from category: {category}")
        else:
            url = "https://official-joke-api.appspot.com/jokes/random"
            logger.info("Fetching random joke (no category specified)")

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                response.raise_for_status()

                # The API returns a list for category requests, single object for random
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    joke_data = data[0]
                else:
                    joke_data = data

                logger.info(f"Successfully fetched joke (ID: {joke_data.get('id')})")

                return {
                    "success": True,
                    "category": joke_data.get("type", "Unknown"),
                    "setup": joke_data.get("setup", ""),
                    "punchline": joke_data.get("punchline", ""),
                    "joke_id": joke_data.get("id"),
                    "full_joke": f"{joke_data.get('setup', '')} {joke_data.get('punchline', '')}",
                }

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching joke: {e.response.status_code}")
            return {
                "success": False,
                "error": f"Failed to fetch joke: HTTP {e.response.status_code}",
            }
        except httpx.RequestError as e:
            logger.error(f"Request error fetching joke: {str(e)}")
            return {
                "success": False,
                "error": "Failed to connect to joke API. Please try again.",
            }
        except Exception as e:
            logger.error(f"Unexpected error fetching joke: {str(e)}")
            return {
                "success": False,
                "error": f"An unexpected error occurred: {str(e)}",
            }
