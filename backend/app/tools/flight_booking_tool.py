"""Flight booking tool for MCP chat application.

This tool books a specific flight and generates a booking confirmation.
Requires human approval before execution (HITL pattern).
"""

import json
import logging
import random
import string
from datetime import datetime, timedelta
from typing import Any

from app.data.flight_data import get_city_info
from app.tools.base import BaseTool

logger = logging.getLogger(__name__)


def generate_pnr() -> str:
    """Generate a random 6-character PNR code.

    Returns:
        6-character uppercase alphanumeric code
    """
    chars = string.ascii_uppercase + string.digits
    return "".join(random.choices(chars, k=6))


class FlightBookingTool(BaseTool):
    """Book a specific flight by flight ID.

    This tool requires human approval before execution as it involves
    a financial transaction (mock booking).
    """

    @property
    def name(self) -> str:
        """Tool name."""
        return "book_selected_flight"

    @property
    def description(self) -> str:
        """Tool description."""
        return (
            "CRITICAL: When user mentions ANY flight ID (like AI-302, 6E-2341, SG-841, UK-956, etc.), you MUST IMMEDIATELY call this tool. "
            "User phrases that require this tool: 'I select flight X', 'Book flight X', 'I want X', 'The second one', 'Choose flight SG-123', etc. "
            "Extract the flight ID from the user's message and pass it as flight_id parameter. "
            "Only flight_id is required - other parameters are optional with defaults (Ahmedabad to Delhi, tomorrow). "
            "This requires approval - the user will be prompted to confirm. Returns PNR and booking confirmation."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        """JSON Schema for tool input parameters."""
        return {
            "type": "object",
            "properties": {
                "flight_id": {
                    "type": "string",
                    "description": "Flight ID to book (e.g., 'AI-302', '6E-2341', '6E-2567')",
                },
                "from_city": {
                    "type": "string",
                    "description": "Origin city name (will use defaults if not provided)",
                },
                "to_city": {
                    "type": "string",
                    "description": "Destination city name (will use defaults if not provided)",
                },
                "date": {
                    "type": "string",
                    "description": "Travel date in YYYY-MM-DD format (will use tomorrow as default if not provided)",
                },
                "passenger_name": {
                    "type": "string",
                    "description": "Passenger name (optional)",
                },
                "passengers": {
                    "type": "number",
                    "description": "Number of passengers (optional, defaults to 1)",
                },
            },
            "required": ["flight_id"],
        }

    @property
    def requires_approval(self) -> bool:
        """This tool requires human approval (financial transaction)."""
        return True

    async def execute(
        self,
        flight_id: str,
        from_city: str = None,
        to_city: str = None,
        date: str = None,
        passenger_name: str = "Guest",
        passengers: int = 1,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Book a flight and generate confirmation.

        Args:
            flight_id: Flight ID to book
            from_city: Origin city (optional, will use Ahmedabad as default)
            to_city: Destination city (optional, will use Delhi as default)
            date: Travel date (optional, will use tomorrow as default)
            passenger_name: Passenger name
            passengers: Number of passengers

        Returns:
            Booking confirmation with PNR and details
        """
        # Provide defaults for optional parameters
        if not from_city:
            from_city = "Ahmedabad"
        if not to_city:
            to_city = "Delhi"
        if not date:
            # Default to tomorrow
            tomorrow = datetime.now() + timedelta(days=1)
            date = tomorrow.strftime("%Y-%m-%d")

        # Normalize city names
        from_city_normalized = " ".join(word.capitalize() for word in from_city.lower().split())
        to_city_normalized = " ".join(word.capitalize() for word in to_city.lower().split())

        # Validate cities exist
        from_info = get_city_info(from_city_normalized)
        to_info = get_city_info(to_city_normalized)

        if not from_info:
            return {
                "success": False,
                "error": f"Origin city '{from_city}' not found.",
            }

        if not to_info:
            return {
                "success": False,
                "error": f"Destination city '{to_city}' not found.",
            }

        # Parse flight ID to get airline and flight number
        parts = flight_id.split("-")
        if len(parts) != 2:
            return {
                "success": False,
                "error": f"Invalid flight ID format: {flight_id}. Expected format: 'AI-302'",
            }

        airline_code, flight_number = parts

        # Airline names mapping
        airline_names = {
            "AI": "Air India",
            "6E": "IndiGo",
            "SG": "SpiceJet",
            "UK": "Vistara",
        }

        airline = airline_names.get(airline_code, airline_code)

        # Generate PNR
        pnr = generate_pnr()

        # Format date for display
        try:
            parsed_date = datetime.strptime(date, "%Y-%m-%d")
            formatted_date = parsed_date.strftime("%B %d, %Y")
        except ValueError:
            formatted_date = date

        # Log the booking
        logger.info(
            f"Booking flight {flight_id}: {from_city_normalized} -> {to_city_normalized} "
            f"on {date} for {passengers} passenger(s)"
        )

        # Create structured data for frontend
        structured_data = {
            "type": "booking_confirmation",
            "data": {
                "pnr": pnr,
                "flight_id": flight_id,
                "airline": airline,
                "airline_code": airline_code,
                "airline_color": {
                    "AI": "#E31C2D",
                    "6E": "#0033A1",
                    "SG": "#FF6600",
                    "UK": "#1D2D5F",
                }.get(airline_code, "#667eea"),
                "from_city": from_city_normalized,
                "to_city": to_city_normalized,
                "from_code": from_info["code"],
                "to_code": to_info["code"],
                "formatted_date": formatted_date,
                "passengers": passengers,
            },
        }
        structured_marker = f"\n\n<!-- STRUCTURED_BOOKING_CONFIRMATION: {json.dumps(structured_data['data'])} -->\n"

        return {
            "success": True,
            "booking_id": pnr,
            "pnr": pnr,
            "flight_id": flight_id,
            "airline": airline,
            "flight_number": flight_number,
            "from_city": from_city_normalized,
            "to_city": to_city_normalized,
            "from_code": from_info["code"],
            "to_code": to_info["code"],
            "date": date,
            "formatted_date": formatted_date,
            "passenger_name": passenger_name,
            "passengers": passengers,
            "status": "confirmed",
            "booking_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "message": f"Flight booked successfully! Your PNR is {pnr}",
            # Structured data for frontend rendering
            "_structured": structured_data,
            # Special message for LLM to include marker
            "_structured_marker": structured_marker,
        }
