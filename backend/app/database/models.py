"""SQLAlchemy ORM models for the database."""

from datetime import date, datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import (
    String,
    Integer,
    Boolean,
    DateTime,
    Date,
    Numeric,
    Text,
    ForeignKey,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func

if TYPE_CHECKING:
    from .models import Flight, Route, Booking


class Base(DeclarativeBase):
    """Base class for all models."""

    pass


class User(Base):
    """User model for authentication."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    bookings: Mapped[list["Booking"]] = relationship(
        "Booking",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    chat_messages: Mapped[list["ChatMessage"]] = relationship(
        "ChatMessage",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at",
    )

    __table_args__ = (
        Index("ix_users_is_active", "is_active"),
    )

    @property
    def full_name(self) -> str:
        """Get the user's full name."""
        return f"{self.first_name} {self.last_name}"

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, full_name={self.full_name})>"


class City(Base):
    """City model for flight origins and destinations."""

    __tablename__ = "cities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(3), unique=True, nullable=False)
    airport_name: Mapped[str] = mapped_column(String(200), nullable=False)
    zone: Mapped[str] = mapped_column(String(50), nullable=False)

    # Relationships
    origin_routes: Mapped[list["Route"]] = relationship(
        "Route",
        foreign_keys="[Route.origin_city_id]",
        back_populates="origin_city",
    )
    destination_routes: Mapped[list["Route"]] = relationship(
        "Route",
        foreign_keys="[Route.destination_city_id]",
        back_populates="destination_city",
    )

    def __repr__(self) -> str:
        return f"<City(id={self.id}, name={self.name}, code={self.code})>"


class Airline(Base):
    """Airline model for flight operators."""

    __tablename__ = "airlines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(2), unique=True, nullable=False)
    price_multiplier: Mapped[float] = mapped_column(Numeric(3, 2), nullable=False)
    color_code: Mapped[str] = mapped_column(String(7), nullable=False)

    # Relationships
    flights: Mapped[list["Flight"]] = relationship(
        "Flight",
        back_populates="airline",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Airline(id={self.id}, name={self.name}, code={self.code})>"


class Route(Base):
    """Route model connecting two cities."""

    __tablename__ = "routes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    origin_city_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("cities.id", ondelete="CASCADE"),
        nullable=False,
    )
    destination_city_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("cities.id", ondelete="CASCADE"),
        nullable=False,
    )
    base_price: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    origin_city: Mapped["City"] = relationship(
        "City",
        foreign_keys=[origin_city_id],
        back_populates="origin_routes",
    )
    destination_city: Mapped["City"] = relationship(
        "City",
        foreign_keys=[destination_city_id],
        back_populates="destination_routes",
    )
    flights: Mapped[list["Flight"]] = relationship(
        "Flight",
        back_populates="route",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("origin_city_id", "destination_city_id", name="uq_route_direction"),
    )

    def __repr__(self) -> str:
        return f"<Route(id={self.id}, origin={self.origin_city_id}, dest={self.destination_city_id})>"


class Flight(Base):
    """Flight model for scheduled flights."""

    __tablename__ = "flights"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    flight_number: Mapped[str] = mapped_column(String(10), nullable=False)
    airline_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("airlines.id", ondelete="CASCADE"),
        nullable=False,
    )
    route_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("routes.id", ondelete="CASCADE"),
        nullable=False,
    )
    departure_time: Mapped[str] = mapped_column(String(5), nullable=False)  # HH:MM format
    arrival_time: Mapped[str] = mapped_column(String(5), nullable=False)  # HH:MM format
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    available_seats: Mapped[int] = mapped_column(Integer, default=180, nullable=False)

    # Relationships
    airline: Mapped["Airline"] = relationship(
        "Airline",
        back_populates="flights",
    )
    route: Mapped["Route"] = relationship(
        "Route",
        back_populates="flights",
    )
    bookings: Mapped[list["Booking"]] = relationship(
        "Booking",
        back_populates="flight",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_flights_flight_number", "flight_number"),
    )

    @property
    def flight_id(self) -> str:
        """Get the formatted flight ID."""
        return f"{self.airline.code}-{self.flight_number}"

    def __repr__(self) -> str:
        return f"<Flight(id={self.id}, flight_number={self.flight_number}, airline_id={self.airline_id})>"


class Booking(Base):
    """Booking model for flight reservations."""

    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    booking_reference: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    flight_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("flights.id", ondelete="SET NULL"),
        nullable=True,
    )
    passenger_name: Mapped[str] = mapped_column(String(100), nullable=False)
    travel_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="confirmed", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="bookings",
    )
    flight: Mapped["Flight"] = relationship(
        "Flight",
        back_populates="bookings",
    )

    __table_args__ = (
        Index("ix_bookings_user_id", "user_id"),
        Index("ix_bookings_booking_reference", "booking_reference"),
        Index("ix_bookings_status", "status"),
    )

    @property
    def pnr(self) -> str:
        """Alias for booking_reference."""
        return self.booking_reference

    def __repr__(self) -> str:
        return f"<Booking(id={self.id}, pnr={self.booking_reference}, user_id={self.user_id})>"


class ChatMessage(Base):
    """Chat message model for persisting conversation history."""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # 'user' or 'assistant'
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="chat_messages",
    )

    __table_args__ = (
        Index("ix_chat_messages_user_id_created", "user_id", "created_at"),
        Index("ix_chat_messages_role", "role"),
    )

    def __repr__(self) -> str:
        content_preview = self.content[:30] + "..." if len(self.content) > 30 else self.content
        return f"<ChatMessage(id={self.id}, role={self.role}, content={content_preview})>"
