"""Seed data for the database.

This script populates the database with initial cities, airlines, routes, and flights.
"""

import asyncio
import random
import string
from datetime import datetime

from sqlalchemy import select

from app.database.connection import get_db_context
from app.database.models import City, Airline, Route, Flight


# Indian cities data
CITIES_DATA = [
    {
        "name": "Delhi",
        "code": "DEL",
        "airport_name": "Indira Gandhi International Airport",
        "zone": "North",
    },
    {
        "name": "Mumbai",
        "code": "BOM",
        "airport_name": "Chhatrapati Shivaji Maharaj International Airport",
        "zone": "West",
    },
    {
        "name": "Ahmedabad",
        "code": "AMD",
        "airport_name": "Sardar Vallabhbhai Patel International Airport",
        "zone": "West",
    },
    {
        "name": "Bangalore",
        "code": "BLR",
        "airport_name": "Kempegowda International Airport",
        "zone": "South",
    },
    {
        "name": "Chennai",
        "code": "MAA",
        "airport_name": "Chennai International Airport",
        "zone": "South",
    },
    {
        "name": "Hyderabad",
        "code": "HYD",
        "airport_name": "Rajiv Gandhi International Airport",
        "zone": "South",
    },
    {
        "name": "Kolkata",
        "code": "CCU",
        "airport_name": "Netaji Subhas Chandra Bose International Airport",
        "zone": "East",
    },
    {
        "name": "Jaipur",
        "code": "JAI",
        "airport_name": "Jaipur International Airport",
        "zone": "North",
    },
    {
        "name": "Goa",
        "code": "GOI",
        "airport_name": "Goa International Airport",
        "zone": "West",
    },
    {
        "name": "Pune",
        "code": "PNQ",
        "airport_name": "Pune Airport",
        "zone": "West",
    },
    {
        "name": "Lucknow",
        "code": "LKO",
        "airport_name": "Chaudhary Charan Singh International Airport",
        "zone": "North",
    },
    {
        "name": "Kochi",
        "code": "COK",
        "airport_name": "Cochin International Airport",
        "zone": "South",
    },
    {
        "name": "Indore",
        "code": "IDR",
        "airport_name": "Devi Ahilyabai Holkar Airport",
        "zone": "Central",
    },
    {
        "name": "Nagpur",
        "code": "NAG",
        "airport_name": "Dr. Babasaheb Ambedkar International Airport",
        "zone": "Central",
    },
    {
        "name": "Udaipur",
        "code": "UDR",
        "airport_name": "Maharana Pratap Airport",
        "zone": "North",
    },
]

# Airlines data
AIRLINES_DATA = [
    {"name": "Air India", "code": "AI", "price_multiplier": 1.2, "color_code": "#E31C2D"},
    {"name": "IndiGo", "code": "6E", "price_multiplier": 1.0, "color_code": "#0033A1"},
    {"name": "SpiceJet", "code": "SG", "price_multiplier": 0.9, "color_code": "#FF6600"},
    {"name": "Vistara", "code": "UK", "price_multiplier": 1.3, "color_code": "#1D2D5F"},
]

# Flight numbers for each airline
FLIGHT_NUMBERS = {
    "AI": ["101", "203", "302", "404", "505", "606", "707", "808", "909", "999"],
    "6E": ["2031", "2105", "2341", "2456", "2567", "2678", "2789", "2890", "2901", "2123"],
    "SG": ["817", "825", "833", "841", "859", "867", "875", "883", "891", "899"],
    "UK": ["956", "964", "972", "980", "998", "945", "953", "961", "979", "987"],
}

# Route durations in minutes
ROUTE_DURATIONS = {
    # Major metro routes
    ("Delhi", "Mumbai"): 115,
    ("Delhi", "Bangalore"): 150,
    ("Delhi", "Chennai"): 155,
    ("Delhi", "Hyderabad"): 130,
    ("Delhi", "Kolkata"): 130,
    ("Mumbai", "Bangalore"): 110,
    ("Mumbai", "Chennai"): 105,
    ("Mumbai", "Hyderabad"): 90,
    ("Mumbai", "Goa"): 60,
    ("Bangalore", "Chennai"): 55,
    ("Bangalore", "Hyderabad"): 60,
    ("Chennai", "Hyderabad"): 75,
    # Delhi to other cities
    ("Delhi", "Ahmedabad"): 80,
    ("Delhi", "Jaipur"): 50,
    ("Delhi", "Lucknow"): 60,
    ("Delhi", "Udaipur"): 70,
    ("Delhi", "Pune"): 100,
    ("Delhi", "Nagpur"): 95,
    ("Delhi", "Indore"): 85,
    ("Delhi", "Kochi"): 195,
    # Mumbai to other cities
    ("Mumbai", "Ahmedabad"): 70,
    ("Mumbai", "Jaipur"): 95,
    ("Mumbai", "Goa"): 60,
    ("Mumbai", "Pune"): 45,
    ("Mumbai", "Hyderabad"): 90,
    ("Mumbai", "Kochi"): 135,
    # Other routes
    ("Ahmedabad", "Bangalore"): 125,
    ("Ahmedabad", "Chennai"): 140,
    ("Ahmedabad", "Hyderabad"): 110,
    ("Ahmedabad", "Goa"): 85,
    ("Bangalore", "Goa"): 70,
    ("Chennai", "Kolkata"): 140,
    ("Hyderabad", "Goa"): 80,
    ("Kolkata", "Bangalore"): 155,
    ("Kolkata", "Hyderabad"): 145,
    ("Lucknow", "Mumbai"): 125,
    ("Lucknow", "Bangalore"): 155,
    ("Jaipur", "Goa"): 110,
    ("Pune", "Goa"): 55,
    ("Pune", "Delhi"): 100,
    ("Indore", "Delhi"): 85,
    ("Indore", "Mumbai"): 80,
    ("Nagpur", "Delhi"): 95,
    ("Nagpur", "Mumbai"): 90,
    ("Kochi", "Mumbai"): 135,
    ("Kochi", "Bangalore"): 65,
    ("Udaipur", "Mumbai"): 90,
    ("Udaipur", "Delhi"): 70,
}


def get_base_price(duration_minutes: int) -> int:
    """Get base price for a route based on duration."""
    if duration_minutes < 90:
        return 3500  # Short
    elif duration_minutes < 150:
        return 5500  # Medium
    else:
        return 8500  # Long


def generate_pnr() -> str:
    """Generate a random booking reference (PNR)."""
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=8))


async def seed_cities() -> dict[str, City]:
    """Seed cities into the database.

    Returns:
        Dictionary mapping city names to City objects
    """
    print("🌍 Seeding cities...")
    cities_by_name = {}

    async with get_db_context() as session:
        # Check if cities already exist
        result = await session.execute(select(City))
        existing_cities = result.scalars().all()

        if existing_cities:
            print(f"   Found {len(existing_cities)} existing cities")
            for city in existing_cities:
                cities_by_name[city.name] = city
            return cities_by_name

        # Create new cities
        for city_data in CITIES_DATA:
            city = City(**city_data)
            session.add(city)
            cities_by_name[city.name] = city

        await session.commit()
        print(f"   ✅ Created {len(CITIES_DATA)} cities")

    return cities_by_name


async def seed_airlines() -> dict[str, Airline]:
    """Seed airlines into the database.

    Returns:
        Dictionary mapping airline codes to Airline objects
    """
    print("✈️  Seeding airlines...")
    airlines_by_code = {}

    async with get_db_context() as session:
        # Check if airlines already exist
        result = await session.execute(select(Airline))
        existing_airlines = result.scalars().all()

        if existing_airlines:
            print(f"   Found {len(existing_airlines)} existing airlines")
            for airline in existing_airlines:
                airlines_by_code[airline.code] = airline
            return airlines_by_code

        # Create new airlines
        for airline_data in AIRLINES_DATA:
            airline = Airline(**airline_data)
            session.add(airline)
            airlines_by_code[airline.code] = airline

        await session.commit()
        print(f"   ✅ Created {len(AIRLINES_DATA)} airlines")

    return airlines_by_code


async def seed_routes(
    cities_by_name: dict[str, City],
    airlines_by_code: dict[str, Airline],
) -> dict[tuple[str, str], Route]:
    """Seed routes into the database.

    Args:
        cities_by_name: Dictionary mapping city names to City objects
        airlines_by_code: Dictionary mapping airline codes to Airline objects

    Returns:
        Dictionary mapping (origin, destination) tuples to Route objects
    """
    print("🛤️  Seeding routes...")
    routes_by_cities = {}

    async with get_db_context() as session:
        # Check if routes already exist - eager load relationships
        from sqlalchemy.orm import selectinload

        result = await session.execute(
            select(Route)
            .options(selectinload(Route.origin_city), selectinload(Route.destination_city))
        )
        existing_routes = result.scalars().all()

        if existing_routes:
            print(f"   Found {len(existing_routes)} existing routes")
            for route in existing_routes:
                key = (route.origin_city.name, route.destination_city.name)
                routes_by_cities[key] = route
            return routes_by_cities

        # Create new routes
        for (origin_name, dest_name), duration in ROUTE_DURATIONS.items():
            origin_city = cities_by_name.get(origin_name)
            dest_city = cities_by_name.get(dest_name)

            if not origin_city or not dest_city:
                continue

            base_price = get_base_price(duration)

            route = Route(
                origin_city_id=origin_city.id,
                destination_city_id=dest_city.id,
                base_price=base_price,
                duration_minutes=duration,
            )
            session.add(route)
            routes_by_cities[(origin_name, dest_name)] = route

        await session.commit()
        print(f"   ✅ Created {len(ROUTE_DURATIONS)} routes")

    return routes_by_cities


async def seed_flights(
    airlines_by_code: dict[str, Airline],
    routes_by_cities: dict[tuple[str, str], Route],
) -> list[Flight]:
    """Seed flights into the database.

    Args:
        airlines_by_code: Dictionary mapping airline codes to Airline objects
        routes_by_cities: Dictionary mapping (origin, destination) tuples to Route objects

    Returns:
        List of created Flight objects
    """
    print("🛫 Seeding flights...")

    async with get_db_context() as session:
        # Check if flights already exist
        result = await session.execute(select(Flight))
        existing_flights = result.scalars().all()

        if existing_flights:
            print(f"   Found {len(existing_flights)} existing flights")
            return list(existing_flights)

        # Create flights for each route
        all_flights = []
        departure_bases = [8, 10, 14, 18]  # 8 AM, 10 AM, 2 PM, 6 PM

        for (origin_name, dest_name), route in routes_by_cities.items():
            duration = route.duration_minutes
            base_price = route.base_price

            # Create flights for this route
            for i, airline_code in enumerate(AIRLINES_DATA):
                airline = airlines_by_code[airline_code["code"]]
                flight_num_choices = FLIGHT_NUMBERS[airline.code]

                # Create 2-3 flights per airline per route
                for j in range(min(3, len(departure_bases))):
                    flight_number = flight_num_choices[j] if j < len(flight_num_choices) else random.choice(flight_num_choices)

                    # Calculate departure and arrival times
                    departure_hour = departure_bases[j % len(departure_bases)]
                    departure_minute = random.choice([0, 15, 30, 45])

                    arrival_minutes = departure_hour * 60 + departure_minute + duration
                    arrival_hour = (arrival_minutes // 60) % 24
                    arrival_minute = arrival_minutes % 60

                    # Calculate price
                    price = int(base_price * float(airline.price_multiplier))
                    price += random.randint(-500, 500)
                    price = max(price, 2500)

                    flight = Flight(
                        flight_number=flight_number,
                        airline_id=airline.id,
                        route_id=route.id,
                        departure_time=f"{departure_hour:02d}:{departure_minute:02d}",
                        arrival_time=f"{arrival_hour:02d}:{arrival_minute:02d}",
                        duration_minutes=duration,
                        price=price,
                        available_seats=180,
                    )
                    session.add(flight)
                    all_flights.append(flight)

        await session.commit()
        print(f"   ✅ Created {len(all_flights)} flights")

        return all_flights


async def seed_all():
    """Seed all data into the database."""
    print("=" * 60)
    print("🌱 Starting database seeding")
    print("=" * 60)

    # Seed in order: cities -> airlines -> routes -> flights
    cities_by_name = await seed_cities()
    airlines_by_code = await seed_airlines()
    routes_by_cities = await seed_routes(cities_by_name, airlines_by_code)
    flights = await seed_flights(airlines_by_code, routes_by_cities)

    print("=" * 60)
    print("✅ Database seeding completed successfully!")
    print(f"   Cities: {len(cities_by_name)}")
    print(f"   Airlines: {len(airlines_by_code)}")
    print(f"   Routes: {len(routes_by_cities)}")
    print(f"   Flights: {len(flights)}")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(seed_all())
