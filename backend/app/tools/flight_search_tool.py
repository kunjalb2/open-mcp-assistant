"""Flight search tool for MCP chat application.

This tool searches for available flights between cities on a specific date.
Uses database for dynamic flight data.
"""

import json
import logging
from datetime import datetime, timedelta, date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db_context
from app.database.models import City, Flight, Route, Airline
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


class FlightSearchTool(BaseTool):
    """Search for flights between cities on a specific date.

    This tool uses database data to generate realistic flight options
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

    async def _get_city_by_name(self, session: AsyncSession, city_name: str) -> City | None:
        """Get a city by name from the database.

        Args:
            session: Database session
            city_name: City name (case-insensitive)

        Returns:
            City object or None
        """
        result = await session.execute(
            select(City).where(City.name.ilike(city_name))
        )
        return result.scalars().first()

    async def _search_flights_from_db(
        self,
        from_city: str,
        to_city: str,
    ) -> list[dict[str, Any]]:
        """Search for flights between two cities from the database.

        Args:
            from_city: Origin city name
            to_city: Destination city name

        Returns:
            List of flight dictionaries
        """
        from sqlalchemy.orm import selectinload

        async with get_db_context() as session:
            # Get cities
            origin_city = await self._get_city_by_name(session, from_city)
            dest_city = await self._get_city_by_name(session, to_city)

            if not origin_city or not dest_city:
                logger.warning(f"Cities not found: {from_city} -> {to_city}")
                return []

            # Get route
            result = await session.execute(
                select(Route).where(
                    Route.origin_city_id == origin_city.id,
                    Route.destination_city_id == dest_city.id,
                )
            )
            route = result.scalars().first()

            if not route:
                logger.warning(f"Route not found: {from_city} -> {to_city}")
                return []

            # Get flights for this route with eager-loaded airline
            result = await session.execute(
                select(Flight)
                .options(selectinload(Flight.airline))
                .where(Flight.route_id == route.id)
                .order_by(Flight.price)
                .limit(10)
            )
            flights = result.scalars().all()

            # Convert to dict format within async context
            flight_list = []
            for flight in flights:
                flight_list.append({
                    "flight_id": f"{flight.airline.code}-{flight.flight_number}",
                    "flight_db_id": flight.id,
                    "airline": flight.airline.name,
                    "airline_code": flight.airline.code,
                    "airline_color": flight.airline.color_code,
                    "flight_number": flight.flight_number,
                    "from_city": origin_city.name,
                    "to_city": dest_city.name,
                    "from_code": origin_city.code,
                    "to_code": dest_city.code,
                    "departure": flight.departure_time,
                    "arrival": flight.arrival_time,
                    "duration": f"{flight.duration_minutes // 60}h {flight.duration_minutes % 60}m",
                    "duration_minutes": flight.duration_minutes,
                    "price": flight.price,
                    "available_seats": flight.available_seats,
                })

            return flight_list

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

        # Check if same city
        if from_city_normalized == to_city_normalized:
            return {
                "success": False,
                "error": "Origin and destination cities cannot be the same.",
            }

        # Search flights from database
        flights_result = await self._search_flights_from_db(from_city_normalized, to_city_normalized)

        if not flights_result:
            return {
                "success": False,
                "error": "No flights found for this route. Please try different cities.",
            }

        # Limit to 4 flights for display
        flights = flights_result[:4]

        # Get city codes from the first flight (already fetched)
        from_code = flights[0].get("from_code")
        to_code = flights[0].get("to_code")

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
            "from_code": from_code,
            "to_code": to_code,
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
