"""Service layer for bookings and flights business logic."""

import logging
import random
import string
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import Booking, Flight, Route, City, Airline, User
from app.bookings.models import (
    FlightSearchResponse,
    BookingResponse,
    RoutesResponse,
    BookingsListResponse,
)

logger = logging.getLogger(__name__)


def generate_pnr() -> str:
    """Generate a random 8-character PNR code.

    Returns:
        8-character uppercase alphanumeric code
    """
    chars = string.ascii_uppercase + string.digits
    return "".join(random.choices(chars, k=8))


class BookingsService:
    """Service for bookings and flights operations."""

    @staticmethod
    async def get_available_destinations(
        session: AsyncSession, from_city_name: str
    ) -> RoutesResponse:
        """Get available destination cities from a given origin.

        Args:
            session: Database session
            from_city_name: Origin city name

        Returns:
            RoutesResponse with available destinations
        """
        from_city_normalized = " ".join(
            word.capitalize() for word in from_city_name.lower().split()
        )

        # Get origin city
        origin_result = await session.execute(
            select(City).where(City.name.ilike(from_city_normalized))
        )
        origin_city = origin_result.scalars().first()

        if not origin_city:
            return RoutesResponse(
                success=False,
                from_city=from_city_name,
                destinations=[],
            )

        # Get all routes from this origin
        routes_result = await session.execute(
            select(Route)
            .options(selectinload(Route.destination_city))
            .where(Route.origin_city_id == origin_city.id)
        )
        routes = routes_result.scalars().all()

        # Format destinations
        destinations = [
            {"name": route.destination_city.name, "code": route.destination_city.code}
            for route in routes
        ]

        return RoutesResponse(
            success=True,
            from_city=origin_city.name,
            from_code=origin_city.code,
            destinations=destinations,
        )

    @staticmethod
    async def search_flights(
        session: AsyncSession,
        from_city: str,
        to_city: str,
        date: str,
        passengers: int,
    ) -> FlightSearchResponse:
        """Search for flights between two cities.

        Args:
            session: Database session
            from_city: Origin city name
            to_city: Destination city name
            date: Travel date
            passengers: Number of passengers

        Returns:
            FlightSearchResponse with available flights
        """
        # Normalize city names
        from_city_normalized = " ".join(
            word.capitalize() for word in from_city.lower().split()
        )
        to_city_normalized = " ".join(
            word.capitalize() for word in to_city.lower().split()
        )

        # Get cities
        from_city_result = await session.execute(
            select(City).where(City.name.ilike(from_city_normalized))
        )
        origin_city = from_city_result.scalars().first()

        to_city_result = await session.execute(
            select(City).where(City.name.ilike(to_city_normalized))
        )
        dest_city = to_city_result.scalars().first()

        if not origin_city or not dest_city:
            return FlightSearchResponse(
                success=False,
                flights=[],
                error="One or both cities not found",
            )

        # Get route
        route_result = await session.execute(
            select(Route).where(
                Route.origin_city_id == origin_city.id,
                Route.destination_city_id == dest_city.id,
            )
        )
        route = route_result.scalars().first()

        if not route:
            return FlightSearchResponse(
                success=False,
                flights=[],
                error="No flights available on this route",
            )

        # Get flights with eager loading
        flights_result = await session.execute(
            select(Flight)
            .options(selectinload(Flight.airline))
            .where(
                Flight.route_id == route.id, Flight.available_seats >= passengers
            )
            .order_by(Flight.price)
            .limit(10)
        )
        flights = flights_result.scalars().all()

        # Format flights
        formatted_flights = []
        for flight in flights:
            formatted_flights.append({
                "id": flight.id,
                "flight_id": f"{flight.airline.code}-{flight.flight_number}",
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

        return FlightSearchResponse(
            success=True,
            flights=formatted_flights,
            from_city=origin_city.name,
            to_city=dest_city.name,
            from_code=origin_city.code,
            to_code=dest_city.code,
        )

    @staticmethod
    async def create_booking(
        session: AsyncSession,
        user_id: int,
        flight_id: int,
        travel_date: str,
        passenger_name: str,
        passengers: int,
    ) -> BookingResponse:
        """Create a flight booking.

        Args:
            session: Database session
            user_id: User ID
            flight_id: Flight database ID
            travel_date: Travel date (YYYY-MM-DD)
            passenger_name: Passenger name
            passengers: Number of passengers

        Returns:
            BookingResponse with booking details

        Raises:
            ValueError: If flight not found or not enough seats
        """
        # Get flight with eager loading
        flight_result = await session.execute(
            select(Flight)
            .options(
                selectinload(Flight.airline),
                selectinload(Flight.route).selectinload(Route.origin_city),
                selectinload(Flight.route).selectinload(Route.destination_city),
            )
            .where(Flight.id == flight_id)
        )
        flight = flight_result.scalars().first()

        if not flight:
            raise ValueError("Flight not found")

        # Check available seats
        if flight.available_seats < passengers:
            raise ValueError(
                f"Not enough seats available. Only {flight.available_seats} seats left."
            )

        # Parse travel date
        try:
            travel_date_obj = datetime.strptime(travel_date, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Invalid date format. Use YYYY-MM-DD")

        # Check if date is in the past
        if travel_date_obj < datetime.now().date():
            raise ValueError("Cannot book flights for past dates")

        # Generate unique PNR
        pnr = generate_pnr()
        existing_result = await session.execute(
            select(Booking).where(Booking.booking_reference == pnr)
        )
        while existing_result.scalars().first():
            pnr = generate_pnr()
            existing_result = await session.execute(
                select(Booking).where(Booking.booking_reference == pnr)
            )

        # Calculate total amount
        total_amount = float(flight.price * passengers)

        # Create booking
        booking = Booking(
            booking_reference=pnr,
            user_id=user_id,
            flight_id=flight.id,
            passenger_name=passenger_name,
            travel_date=travel_date_obj,
            total_amount=total_amount,
            status="confirmed",
        )

        session.add(booking)

        # Update available seats
        flight.available_seats -= passengers

        await session.commit()
        await session.refresh(booking)

        # Get flight details for response
        airline = flight.airline
        route = flight.route
        origin_city = route.origin_city if route else None
        dest_city = route.destination_city if route else None

        return BookingResponse(
            success=True,
            booking_id=booking.id,
            pnr=pnr,
            flight_id=f"{airline.code}-{flight.flight_number}",
            airline=airline.name,
            airline_code=airline.code,
            from_city=origin_city.name if origin_city else "N/A",
            to_city=dest_city.name if dest_city else "N/A",
            from_code=origin_city.code if origin_city else "N/A",
            to_code=dest_city.code if dest_city else "N/A",
            departure=flight.departure_time,
            arrival=flight.arrival_time,
            travel_date=travel_date_obj.isoformat(),
            passenger_name=passenger_name,
            passengers=passengers,
            total_amount=total_amount,
            status="confirmed",
        )

    @staticmethod
    async def get_user_bookings(
        session: AsyncSession,
        user_id: int,
        page: int = 1,
        limit: int = 10,
        search: str = "",
        sort_by: str = "booking_time",
        sort_order: str = "desc",
    ) -> BookingsListResponse:
        """Get bookings for a user with pagination.

        Args:
            session: Database session
            user_id: User ID
            page: Page number
            limit: Items per page
            search: Search query
            sort_by: Sort field
            sort_order: Sort order

        Returns:
            BookingsListResponse with bookings and pagination
        """
        # Validate pagination params
        page = max(1, page)
        limit = min(50, max(1, limit))
        offset = (page - 1) * limit

        # Build base query with eager loading
        from sqlalchemy import or_, desc, asc

        query = (
            select(Booking)
            .options(
                selectinload(Booking.flight).selectinload(Flight.airline),
                selectinload(Booking.flight)
                .selectinload(Flight.route)
                .selectinload(Route.origin_city),
                selectinload(Booking.flight)
                .selectinload(Flight.route)
                .selectinload(Route.destination_city),
            )
            .where(Booking.user_id == user_id)
        )

        # Apply search filter
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Booking.booking_reference.ilike(search_term),
                    Booking.passenger_name.ilike(search_term),
                )
            )

        # Apply sorting
        sort_column = {
            "booking_time": Booking.created_at,
            "travel_date": Booking.travel_date,
            "total_amount": Booking.total_amount,
            "pnr": Booking.booking_reference,
        }.get(sort_by, Booking.created_at)

        if sort_order == "asc":
            query = query.order_by(asc(sort_column))
        else:
            query = query.order_by(desc(sort_column))

        # Get total count
        count_query = select(Booking).where(Booking.user_id == user_id)
        if search:
            search_term = f"%{search}%"
            count_query = count_query.where(
                or_(
                    Booking.booking_reference.ilike(search_term),
                    Booking.passenger_name.ilike(search_term),
                )
            )
        count_result = await session.execute(count_query)
        total_count = len(count_result.scalars().all())

        # Get paginated results
        result = await session.execute(query.offset(offset).limit(limit))
        bookings = result.scalars().all()

        # Format bookings
        formatted_bookings = []
        for booking in bookings:
            flight = booking.flight
            airline = flight.airline if flight else None
            route = flight.route if flight else None
            origin_city = route.origin_city if route else None
            dest_city = route.destination_city if route else None

            formatted_bookings.append({
                "id": booking.id,
                "pnr": booking.booking_reference,
                "flight_id": f"{airline.code}-{flight.flight_number}"
                if airline and flight
                else "N/A",
                "airline": airline.name if airline else "N/A",
                "airline_code": airline.code if airline else "N/A",
                "from_city": origin_city.name if origin_city else "N/A",
                "to_city": dest_city.name if dest_city else "N/A",
                "from_code": origin_city.code if origin_city else "N/A",
                "to_code": dest_city.code if dest_city else "N/A",
                "departure": flight.departure_time if flight else "N/A",
                "arrival": flight.arrival_time if flight else "N/A",
                "travel_date": booking.travel_date.isoformat()
                if booking.travel_date
                else None,
                "passenger_name": booking.passenger_name,
                "total_amount": float(booking.total_amount)
                if booking.total_amount
                else 0,
                "status": booking.status,
                "booking_time": booking.created_at.isoformat()
                if booking.created_at
                else None,
            })

        total_pages = (total_count + limit - 1) // limit

        return BookingsListResponse(
            bookings=formatted_bookings,
            pagination={
                "page": page,
                "limit": limit,
                "total_count": total_count,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1,
            },
        )
