"""Mock flight data for the flight booking tool.

Contains Indian cities, airlines, and flight route templates.
"""

from typing import Any


# Indian cities with airport codes
CITIES = {
    "Delhi": {
        "code": "DEL",
        "airport": "Indira Gandhi International Airport",
        "zone": "North",
    },
    "Mumbai": {
        "code": "BOM",
        "airport": "Chhatrapati Shivaji Maharaj International Airport",
        "zone": "West",
    },
    "Ahmedabad": {
        "code": "AMD",
        "airport": "Sardar Vallabhbhai Patel International Airport",
        "zone": "West",
    },
    "Bangalore": {
        "code": "BLR",
        "airport": "Kempegowda International Airport",
        "zone": "South",
    },
    "Chennai": {
        "code": "MAA",
        "airport": "Chennai International Airport",
        "zone": "South",
    },
    "Hyderabad": {
        "code": "HYD",
        "airport": "Rajiv Gandhi International Airport",
        "zone": "South",
    },
    "Kolkata": {
        "code": "CCU",
        "airport": "Netaji Subhas Chandra Bose International Airport",
        "zone": "East",
    },
    "Jaipur": {
        "code": "JAI",
        "airport": "Jaipur International Airport",
        "zone": "North",
    },
    "Goa": {
        "code": "GOI",
        "airport": "Goa International Airport",
        "zone": "West",
    },
    "Pune": {
        "code": "PNQ",
        "airport": "Pune Airport",
        "zone": "West",
    },
    "Lucknow": {
        "code": "LKO",
        "airport": "Chaudhary Charan Singh International Airport",
        "zone": "North",
    },
    "Kochi": {
        "code": "COK",
        "airport": "Cochin International Airport",
        "zone": "South",
    },
    "Indore": {
        "code": "IDR",
        "airport": "Devi Ahilyabai Holkar Airport",
        "zone": "Central",
    },
    "Nagpur": {
        "code": "NAG",
        "airport": "Dr. Babasaheb Ambedkar International Airport",
        "zone": "Central",
    },
    "Udaipur": {
        "code": "UDR",
        "airport": "Maharana Pratap Airport",
        "zone": "North",
    },
}

# Airlines with their codes and base pricing multipliers
AIRLINES = [
    {"name": "Air India", "code": "AI", "price_multiplier": 1.2, "color": "#E31C2D"},
    {"name": "IndiGo", "code": "6E", "price_multiplier": 1.0, "color": "#0033A1"},
    {"name": "SpiceJet", "code": "SG", "price_multiplier": 0.9, "color": "#FF6600"},
    {"name": "Vistara", "code": "UK", "price_multiplier": 1.3, "color": "#1D2D5F"},
]

# Flight numbers for each airline
FLIGHT_NUMBERS = {
    "AI": ["101", "203", "302", "404", "505", "606", "707", "808", "909", "999"],
    "6E": ["2031", "2105", "2341", "2456", "2567", "2678", "2789", "2890", "2901", "2123"],
    "SG": ["817", "825", "833", "841", "859", "867", "875", "883", "891", "899"],
    "UK": ["956", "964", "972", "980", "998", "945", "953", "961", "979", "987"],
}

# Base prices for different route types (in INR)
ROUTE_PRICES = {
    "short": 3500,  # < 2 hours
    "medium": 5500,  # 2-4 hours
    "long": 8500,  # > 4 hours
}

# Predefined routes with estimated flight durations (in minutes)
ROUTE_DURATIONS: dict[tuple[str, str], int] = {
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


def get_city_code(city: str) -> str | None:
    """Get airport code for a city.

    Args:
        city: City name

    Returns:
        Airport code or None if city not found
    """
    city_data = CITIES.get(city)
    return city_data["code"] if city_data else None


def get_city_info(city: str) -> dict[str, str] | None:
    """Get full city information.

    Args:
        city: City name

    Returns:
        City data dict or None if city not found
    """
    return CITIES.get(city)


def get_route_duration(from_city: str, to_city: str) -> int:
    """Get flight duration between two cities in minutes.

    Args:
        from_city: Origin city
        to_city: Destination city

    Returns:
        Duration in minutes, or 120 if route not found
    """
    route = (from_city, to_city)
    # Check both directions
    duration = ROUTE_DURATIONS.get(route) or ROUTE_DURATIONS.get((to_city, from_city))
    return duration if duration else 120


def get_base_price(from_city: str, to_city: str) -> int:
    """Get base price for a route based on duration.

    Args:
        from_city: Origin city
        to_city: Destination city

    Returns:
        Base price in INR
    """
    duration = get_route_duration(from_city, to_city)

    if duration < 90:
        return ROUTE_PRICES["short"]
    elif duration < 150:
        return ROUTE_PRICES["medium"]
    else:
        return ROUTE_PRICES["long"]


def generate_flights(
    from_city: str, to_city: str, count: int = 4
) -> list[dict[str, Any]]:
    """Generate mock flight options for a route.

    Args:
        from_city: Origin city
        to_city: Destination city
        count: Number of flights to generate

    Returns:
        List of flight dictionaries
    """
    import random

    from_info = get_city_info(from_city)
    to_info = get_city_info(to_city)

    if not from_info or not to_info:
        return []

    base_price = get_base_price(from_city, to_city)
    duration = get_route_duration(from_city, to_city)

    flights = []

    # Generate departure times throughout the day
    departure_bases = [8, 10, 14, 18]  # 8 AM, 10 AM, 2 PM, 6 PM

    for i in range(count):
        airline = random.choice(AIRLINES)
        flight_num = random.choice(FLIGHT_NUMBERS[airline["code"]])

        # Calculate departure and arrival times
        departure_hour = departure_bases[i] if i < len(departure_bases) else random.choice(departure_bases)
        departure_minute = random.choice([0, 15, 30, 45])

        arrival_minutes = departure_hour * 60 + departure_minute + duration
        arrival_hour = (arrival_minutes // 60) % 24
        arrival_minute = arrival_minutes % 60

        # Apply price multiplier and add some variation
        price = int(base_price * airline["price_multiplier"])
        price += random.randint(-500, 500)  # Add random variation
        price = max(price, 2500)  # Minimum price

        flights.append(
            {
                "flight_id": f"{airline['code']}-{flight_num}",
                "airline": airline["name"],
                "airline_code": airline["code"],
                "airline_color": airline["color"],
                "flight_number": flight_num,
                "from_city": from_city,
                "to_city": to_city,
                "from_code": from_info["code"],
                "to_code": to_info["code"],
                "departure": f"{departure_hour:02d}:{departure_minute:02d}",
                "arrival": f"{arrival_hour:02d}:{arrival_minute:02d}",
                "duration": f"{duration // 60}h {duration % 60}m",
                "duration_minutes": duration,
                "price": price,
            }
        )

    # Sort by price (lowest first)
    flights.sort(key=lambda x: x["price"])

    return flights


def get_all_cities() -> list[str]:
    """Get list of all available cities.

    Returns:
        List of city names
    """
    return list(CITIES.keys())
