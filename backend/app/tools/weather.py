"""Weather tool for MCP chat application."""

import random
from app.tools.base import BaseTool


class WeatherTool(BaseTool):
    """Weather finder tool using mock data."""

    @property
    def name(self) -> str:
        return "get_weather"

    @property
    def description(self) -> str:
        return "Get the current weather for a specific location. Returns temperature and weather conditions."

    @property
    def input_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "The city or location name, e.g. 'New York', 'London', 'Tokyo'",
                }
            },
            "required": ["location"],
        }

    @property
    def requires_approval(self) -> bool:
        """This tool requires human approval."""
        return False

    async def execute(self, location: str, **kwargs) -> dict:
        """Get mock weather data for a location.

        Args:
            location: The location to get weather for

        Returns:
            Weather data dictionary
        """
        # Mock weather data - in production, call a real weather API
        conditions = ["Sunny", "Cloudy", "Rainy", "Partly Cloudy", "Windy", "Clear"]
        temperatures = {
            "New York": random.randint(40, 80),
            "London": random.randint(35, 70),
            "Tokyo": random.randint(50, 85),
            "Paris": random.randint(40, 75),
            "Sydney": random.randint(55, 90),
            "Dubai": random.randint(70, 110),
            "Mumbai": random.randint(75, 95),
            "Singapore": random.randint(75, 90),
        }

        temp = temperatures.get(location, random.randint(30, 90))
        condition = random.choice(conditions)

        return {
            "location": location,
            "temperature": temp,
            "temperature_unit": "Fahrenheit",
            "condition": condition,
            "humidity": random.randint(30, 90),
            "description": f"The current weather in {location} is {condition.lower()} with a temperature of {temp}°F.",
        }
