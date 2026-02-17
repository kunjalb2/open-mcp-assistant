"""Flight search tool for MCP chat application.

This tool searches for available flights between cities on a specific date.
Uses mock data from flight_data module.
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Any

from app.data.flight_data import generate_flights, get_city_info, get_all_cities
from app.tools.base import BaseTool

logger = logging.getLogger(__name__)

# Days of week mapping
DAYS_OF_WEEK = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}

logger = logging.getLogger(__name__)


class FlightSearchTool(BaseTool):
    """Search for flights between cities on a specific date.

    This tool uses mock data to generate realistic flight options
    with airlines, times, and pricing.
    """

    @property
    def name(self) -> str:
        """Tool name."""
        return "search_flights"

    @property
    def description(self) -> str:
        """Tool description."""
        return (
            "Search for available flights between two cities on a specific date. "
            "Use this tool whenever the user asks about flights, air travel, or booking tickets. "
            "Requires: from_city (origin), to_city (destination), date (YYYY-MM-DD format). "
            "Available cities: Delhi, Mumbai, Ahmedabad, Bangalore, Chennai, Hyderabad, Kolkata, Jaipur, Goa, Pune, Lucknow, Kochi, Indore, Nagpur, Udaipur. "
            "Returns 3-4 flight options with airlines, departure/arrival times, duration, and prices."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        """JSON Schema for tool input parameters."""
        return {
            "type": "object",
            "properties": {
                "from_city": {
                    "type": "string",
                    "description": "Origin city name (e.g., 'Delhi', 'Mumbai', 'Ahmedabad')",
                },
                "to_city": {
                    "type": "string",
                    "description": "Destination city name (e.g., 'Delhi', 'Bangalore', 'Chennai')",
                },
                "date": {
                    "type": "string",
                    "description": "Travel date. Supports relative dates like 'tomorrow', 'this Sunday', 'next Monday' or absolute dates like '2026-03-15'",
                },
                "passengers": {
                    "type": "number",
                    "description": "Number of passengers (optional, defaults to 1)",
                },
            },
            "required": ["from_city", "to_city", "date"],
        }

    @property
    def requires_approval(self) -> bool:
        """This tool does not require human approval."""
        return False

    def _normalize_date(self, date_str: str) -> tuple[bool, str | None, datetime | None]:
        """Normalize relative dates to absolute dates.

        Handles expressions like:
        - "tomorrow", "today"
        - "this Sunday", "next Monday"
        - "in 3 days", "next week"

        Args:
            date_str: Date string that may be relative or absolute

        Returns:
            Tuple of (is_valid, error_message, parsed_date)
        """
        today = datetime.now()
        date_str_lower = date_str.lower().strip()

        # Handle "today"
        if date_str_lower == "today":
            return True, None, today

        # Handle "tomorrow"
        if date_str_lower == "tomorrow":
            return True, None, today + timedelta(days=1)

        # Handle "this <dayOfWeek>" - find the next occurrence of the day
        if date_str_lower.startswith("this "):
            day_name = date_str_lower.replace("this ", "").strip()
            if day_name in DAYS_OF_WEEK:
                target_day = DAYS_OF_WEEK[day_name]
                current_day = today.weekday()

                # Days until target day (0 if today is the target day)
                days_until = (target_day - current_day) % 7
                if days_until == 0:
                    days_until = 7  # If it's the same day, use next week

                result_date = today + timedelta(days=days_until)
                return True, None, result_date

        # Handle "next <dayOfWeek>" - find the occurrence in next week
        if date_str_lower.startswith("next "):
            day_name = date_str_lower.replace("next ", "").strip()
            if day_name in DAYS_OF_WEEK:
                target_day = DAYS_OF_WEEK[day_name]
                current_day = today.weekday()

                # Days until target day in next week
                days_until = (target_day - current_day) % 7
                days_until += 7  # Add 7 for "next" week

                result_date = today + timedelta(days=days_until)
                return True, None, result_date

        # Try parsing as YYYY-MM-DD
        try:
            parsed_date = datetime.strptime(date_str, "%Y-%m-%d")
            return True, None, parsed_date
        except ValueError:
            pass

        # Handle "in X days"
        if date_str_lower.startswith("in ") and "day" in date_str_lower:
            try:
                parts = date_str_lower.replace("in ", "").split()
                num_days = int(parts[0])
                return True, None, today + timedelta(days=num_days)
            except (ValueError, IndexError):
                pass

        # Could not parse
        return False, f"Could not understand date: '{date_str}'. Try specific dates like '2026-02-20' or relative dates like 'tomorrow', 'this Sunday', 'next Monday'", None

    async def execute(
        self, from_city: str, to_city: str, date: str, passengers: int = 1, **kwargs: Any
    ) -> dict[str, Any]:
        """Search for flights between cities.

        Args:
            from_city: Origin city
            to_city: Destination city
            date: Travel date (can be relative like "tomorrow", "this Sunday" or YYYY-MM-DD)
            passengers: Number of passengers (optional)

        Returns:
            Flight search results with structured data
        """
        # Normalize and validate date (handles relative dates like "tomorrow", "this Sunday")
        is_valid, error_msg, parsed_date = self._normalize_date(date)
        if not is_valid:
            logger.warning(f"Invalid date provided: {date}")
            return {
                "success": False,
                "error": error_msg,
            }

        # Additional validation: check if date is in the past
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        search_date = parsed_date.replace(hour=0, minute=0, second=0, microsecond=0)

        if search_date < today:
            return {
                "success": False,
                "error": "Cannot book flights for past dates",
            }

        # Check if date is too far in future (more than 1 year)
        max_date = today + timedelta(days=365)
        if search_date > max_date:
            return {
                "success": False,
                "error": "Cannot book flights more than 1 year in advance",
            }

        # Normalize city names (capitalize each word)
        from_city_normalized = " ".join(word.capitalize() for word in from_city.lower().split())
        to_city_normalized = " ".join(word.capitalize() for word in to_city.lower().split())

        # Validate cities
        from_info = get_city_info(from_city_normalized)
        to_info = get_city_info(to_city_normalized)

        if not from_info:
            return {
                "success": False,
                "error": f"Origin city '{from_city}' not found. Please check the city name.",
            }

        if not to_info:
            return {
                "success": False,
                "error": f"Destination city '{to_city}' not found. Please check the city name.",
            }

        # Check if same city
        if from_city_normalized == to_city_normalized:
            return {
                "success": False,
                "error": "Origin and destination cities cannot be the same.",
            }

        # Generate flights
        flights = generate_flights(from_city_normalized, to_city_normalized, count=4)

        if not flights:
            return {
                "success": False,
                "error": "No flights found for this route.",
            }

        # Format date for display
        formatted_date = parsed_date.strftime("%B %d, %Y")
        day_of_week = parsed_date.strftime("%A")

        logger.info(
            f"Found {len(flights)} flights from {from_city_normalized} to "
            f"{to_city_normalized} on {formatted_date}"
        )

        # Create structured data for frontend
        structured_data = {
            "type": "flight_options",
            "data": {
                "from_city": from_city_normalized,
                "to_city": to_city_normalized,
                "date": formatted_date,
                "day_of_week": day_of_week,
                "flights": flights,
            },
        }
        structured_marker = f"\n\n<!-- STRUCTURED_FLIGHT_OPTIONS: {json.dumps(structured_data['data'])} -->\n"

        return {
            "success": True,
            "from_city": from_city_normalized,
            "to_city": to_city_normalized,
            "from_code": from_info["code"],
            "to_code": to_info["code"],
            "date": date,
            "formatted_date": formatted_date,
            "day_of_week": day_of_week,
            "passengers": passengers,
            "flights": flights,
            # Structured data for frontend rendering
            "_structured": structured_data,
            # Special message for LLM to include marker
            "_structured_marker": structured_marker,
        }
