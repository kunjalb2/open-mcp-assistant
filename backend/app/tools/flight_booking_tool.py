"""Flight booking tool for MCP chat application.

This tool books a specific flight and generates a booking confirmation.
Requires human approval before execution (HITL pattern).
Stores bookings in the database.
"""

import json
import logging
import random
import string
from datetime import datetime, timedelta, date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.connection import get_db_context
from app.database.models import City, Flight, Booking, User, Airline, Route
from app.tools.base import BaseTool

logger = logging.getLogger(__name__)


def generate_pnr() -> str:
    """Generate a random 8-character PNR code.

    Returns:
        8-character uppercase alphanumeric code
    """
    chars = string.ascii_uppercase + string.digits
    return "".join(random.choices(chars, k=8))


class FlightBookingTool(BaseTool):
    """Book a specific flight by flight ID.

    This tool requires human approval before execution as it involves
    a financial transaction (mock booking).
    """

    def __init__(self):
        """Initialize the flight booking tool."""
        super().__init__()
        # Default user_id will be set from context
        self._user_id = None

    def set_user_id(self, user_id: int) -> None:
        """Set the user ID for the booking context.

        Args:
            user_id: The authenticated user's ID
        """
        self._user_id = user_id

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

    async def _get_flight_by_id_string(
        self,
        session: AsyncSession,
        flight_id_str: str,
    ) -> Flight | None:
        """Get a flight by its string ID (e.g., 'AI-302').

        Args:
            session: Database session
            flight_id_str: Flight ID string (e.g., 'AI-302')

        Returns:
            Flight object or None
        """
        parts = flight_id_str.split("-")
        if len(parts) != 2:
            return None

        airline_code, flight_number = parts

        # Query for flight with matching airline code and flight number
        # Eager load airline, route, and nested city relationships
        result = await session.execute(
            select(Flight)
            .options(
                selectinload(Flight.airline),
                selectinload(Flight.route).selectinload(Route.origin_city),
                selectinload(Flight.route).selectinload(Route.destination_city),
            )
            .join(Flight.airline)
            .where(Airline.code == airline_code, Flight.flight_number == flight_number)
        )
        return result.scalars().first()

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
        # Check if user_id is set
        if self._user_id is None:
            logger.warning("Booking attempt without user_id context")
            return {
                "success": False,
                "error": "Authentication required for booking. Please log in first.",
            }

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

        # Get flight from database
        async with get_db_context() as session:
            flight = await self._get_flight_by_id_string(session, flight_id)

            if not flight:
                return {
                    "success": False,
                    "error": f"Flight '{flight_id}' not found. Please search for flights first.",
                }

            # Get cities for validation
            origin_city = await self._get_city_by_name(session, from_city_normalized)
            dest_city = await self._get_city_by_name(session, to_city_normalized)

            if not origin_city or not dest_city:
                return {
                    "success": False,
                    "error": f"City information not found for '{from_city}' or '{to_city}'.",
                }

            # Check if flight route matches the cities
            route = flight.route
            if (route.origin_city_id != origin_city.id or
                route.destination_city_id != dest_city.id):
                # The flight exists but might be for different cities
                # We'll still allow booking but use the flight's actual route
                origin_city = route.origin_city
                dest_city = route.destination_city
                logger.info(f"Flight route differs from provided cities, using actual route")

            # Check available seats
            if flight.available_seats < passengers:
                return {
                    "success": False,
                    "error": f"Not enough seats available. Only {flight.available_seats} seats left.",
                }

            # Generate unique PNR
            pnr = generate_pnr()

            # Check if PNR already exists
            existing = await session.execute(
                select(Booking).where(Booking.booking_reference == pnr)
            )
            while existing.scalars().first():
                pnr = generate_pnr()
                existing = await session.execute(
                    select(Booking).where(Booking.booking_reference == pnr)
                )

            # Parse travel date
            try:
                travel_date = datetime.strptime(date, "%Y-%m-%d").date()
            except ValueError:
                travel_date = datetime.now().date() + timedelta(days=1)

            # Calculate total amount
            total_amount = float(flight.price * passengers)

            # Get user for passenger name if not provided
            if passenger_name == "Guest":
                user_result = await session.execute(
                    select(User).where(User.id == self._user_id)
                )
                user = user_result.scalars().first()
                if user:
                    passenger_name = user.full_name

            # Create booking
            booking = Booking(
                booking_reference=pnr,
                user_id=self._user_id,
                flight_id=flight.id,
                passenger_name=passenger_name,
                travel_date=travel_date,
                total_amount=total_amount,
                status="confirmed",
            )

            session.add(booking)

            # Update available seats
            flight.available_seats -= passengers

            await session.commit()
            await session.refresh(booking)

            # Format date for display
            formatted_date = travel_date.strftime("%B %d, %Y")

            # Collect all data we need after session closes
            booking_id = booking.id
            airline_name = flight.airline.name
            airline_code = flight.airline.code
            flight_number = flight.flight_number
            origin_city_name = origin_city.name
            origin_city_code = origin_city.code
            dest_city_name = dest_city.name
            dest_city_code = dest_city.code
            departure_time = flight.departure_time
            arrival_time = flight.arrival_time

            logger.info(
                f"Booking created: PNR={pnr}, flight={flight_id}, "
                f"user_id={self._user_id}, passengers={passengers}"
            )

        # Airline color mapping (done outside session context)
        airline_colors = {
            "AI": "#E31C2D",
            "6E": "#0033A1",
            "SG": "#FF6600",
            "UK": "#1D2D5F",
        }

        # Create structured data for frontend
        structured_data = {
            "type": "booking_confirmation",
            "data": {
                "pnr": pnr,
                "flight_id": flight_id,
                "airline": airline_name,
                "airline_code": airline_code,
                "airline_color": airline_colors.get(airline_code, "#667eea"),
                "from_city": origin_city_name,
                "to_city": dest_city_name,
                "from_code": origin_city_code,
                "to_code": dest_city_code,
                "departure": departure_time,
                "arrival": arrival_time,
                "formatted_date": formatted_date,
                "passengers": passengers,
                "passenger_name": passenger_name,
                "total_amount": total_amount,
            },
        }
        structured_marker = f"\n\n<!-- STRUCTURED_BOOKING_CONFIRMATION: {json.dumps(structured_data['data'])} -->\n"

        return {
            "success": True,
            "booking_id": booking_id,
            "pnr": pnr,
            "flight_id": flight_id,
            "airline": airline_name,
            "flight_number": flight_number,
            "from_city": origin_city_name,
            "to_city": dest_city_name,
            "from_code": origin_city_code,
            "to_code": dest_city_code,
            "date": date,
            "formatted_date": formatted_date,
            "departure": departure_time,
            "arrival": arrival_time,
            "passenger_name": passenger_name,
            "passengers": passengers,
            "total_amount": total_amount,
            "status": "confirmed",
            "booking_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "message": f"Flight booked successfully! Your PNR is {pnr}",
            # Structured data for frontend rendering
            "_structured": structured_data,
            # Special message for LLM to include marker
            "_structured_marker": structured_marker,
        }
