"""FastAPI router for bookings and flights endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query

from app.bookings.models import (
    FlightSearchRequest,
    FlightSearchResponse,
    BookingRequest,
    BookingResponse,
    RoutesResponse,
    BookingsListResponse,
)
from app.bookings.service import BookingsService
from app.auth.dependencies import get_current_user, get_current_user_optional
from app.database.models import User
from app.database.connection import get_db_context

logger = logging.getLogger(__name__)

# Create router
bookings_router = APIRouter(prefix="/api", tags=["Bookings & Flights"])


@bookings_router.get("/flights/routes", response_model=RoutesResponse)
async def get_flight_routes(
    from_city: str = Query(..., description="Origin city name"),
    current_user: User = Depends(get_current_user_optional),
) -> RoutesResponse:
    """Get available destination cities from a given origin.

    Args:
        from_city: Origin city name
        current_user: Authenticated user (optional for this endpoint)

    Returns:
        RoutesResponse with available destinations
    """
    logger.info(f"🔍 Getting flight routes from: {from_city}")

    async with get_db_context() as session:
        result = await BookingsService.get_available_destinations(session, from_city)

        if result.success:
            logger.info(f"   ✅ Found {len(result.destinations)} destinations")
        else:
            logger.warning(f"   ❌ No routes found from {from_city}")

        return result


@bookings_router.post("/flights/search", response_model=FlightSearchResponse)
async def search_flights(
    request: FlightSearchRequest,
    current_user: User = Depends(get_current_user),
) -> FlightSearchResponse:
    """Search for flights between two cities.

    Args:
        request: Flight search parameters
        current_user: Authenticated user

    Returns:
        FlightSearchResponse with available flights
    """
    logger.info(
        f"🔍 Flight search: {request.from_city} → {request.to_city} on {request.date}"
    )

    async with get_db_context() as session:
        result = await BookingsService.search_flights(
            session,
            request.from_city,
            request.to_city,
            request.date,
            request.passengers,
        )

        if result.success:
            logger.info(f"   ✅ Found {len(result.flights)} flights")
        else:
            logger.warning(f"   ❌ Search failed: {result.error}")

        return result


@bookings_router.post("/flights/book", response_model=BookingResponse)
async def create_booking(
    request: BookingRequest,
    current_user: User = Depends(get_current_user),
) -> BookingResponse:
    """Create a flight booking.

    Args:
        request: Booking details
        current_user: Authenticated user

    Returns:
        BookingResponse with booking confirmation

    Raises:
        HTTPException: If booking fails
    """
    logger.info(
        f"📝 Booking request: flight_id={request.flight_id}, user={current_user.id}"
    )

    async with get_db_context() as session:
        try:
            result = await BookingsService.create_booking(
                session,
                current_user.id,
                request.flight_id,
                request.travel_date,
                request.passenger_name,
                request.passengers,
            )

            logger.info(f"   ✅ Booking created: PNR={result.pnr}")
            return result

        except ValueError as e:
            logger.warning(f"   ❌ Booking failed: {e}")
            raise HTTPException(status_code=400, detail=str(e))


@bookings_router.get("/bookings", response_model=BookingsListResponse)
async def get_bookings(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=50, description="Items per page"),
    search: str = Query("", description="Search query"),
    sort_by: str = Query("booking_time", description="Sort field"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="Sort order"),
    current_user: User = Depends(get_current_user),
) -> BookingsListResponse:
    """Get bookings for the current user with pagination.

    Args:
        page: Page number (1-indexed)
        limit: Items per page
        search: Search query (searches PNR, passenger name)
        sort_by: Field to sort by
        sort_order: Sort order (asc or desc)
        current_user: Authenticated user

    Returns:
        BookingsListResponse with bookings and pagination
    """
    logger.info(
        f"📋 Bookings requested: user={current_user.id}, page={page}, "
        f"search={search}, sort={sort_by} {sort_order}"
    )

    async with get_db_context() as session:
        result = await BookingsService.get_user_bookings(
            session,
            current_user.id,
            page,
            limit,
            search,
            sort_by,
            sort_order,
        )

        logger.info(
            f"   ✅ Returning {len(result.bookings)} bookings "
            f"(page {result.pagination['page']}/{result.pagination['total_pages']})"
        )

        return result
