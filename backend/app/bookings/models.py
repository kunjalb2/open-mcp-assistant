"""Pydantic models for bookings and flights API."""

from pydantic import BaseModel, Field


class FlightSearchRequest(BaseModel):
    """Request model for flight search."""

    from_city: str = Field(..., description="Origin city name")
    to_city: str = Field(..., description="Destination city name")
    date: str = Field(..., description="Travel date (YYYY-MM-DD)")
    passengers: int = Field(default=1, ge=1, le=6, description="Number of passengers")


class FlightSearchResponse(BaseModel):
    """Response model for flight search."""

    success: bool
    flights: list = []
    from_city: str | None = None
    to_city: str | None = None
    from_code: str | None = None
    to_code: str | None = None
    error: str | None = None


class BookingRequest(BaseModel):
    """Request model for creating a booking."""

    flight_id: int = Field(..., description="Flight database ID")
    travel_date: str = Field(..., description="Travel date (YYYY-MM-DD)")
    passenger_name: str = Field(..., min_length=1, description="Passenger name")
    passengers: int = Field(default=1, ge=1, le=6, description="Number of passengers")


class BookingResponse(BaseModel):
    """Response model for booking confirmation."""

    success: bool
    booking_id: int | None = None
    pnr: str | None = None
    flight_id: str | None = None
    airline: str | None = None
    airline_code: str | None = None
    from_city: str | None = None
    to_city: str | None = None
    from_code: str | None = None
    to_code: str | None = None
    departure: str | None = None
    arrival: str | None = None
    travel_date: str | None = None
    passenger_name: str | None = None
    passengers: int | None = None
    total_amount: float | None = None
    status: str | None = None


class RoutesResponse(BaseModel):
    """Response model for flight routes."""

    success: bool
    from_city: str | None = None
    from_code: str | None = None
    destinations: list = []


class BookingsListResponse(BaseModel):
    """Response model for bookings list."""

    bookings: list
    pagination: dict
