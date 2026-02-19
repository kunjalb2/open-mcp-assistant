const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

/**
 * Get available destination cities from a given origin.
 *
 * @param {string} fromCity - Origin city name
 * @returns {Promise<Object>} Available destinations
 */
export async function getFlightRoutes(fromCity) {
  const params = new URLSearchParams({ from_city: fromCity });
  const response = await fetch(`${API_BASE_URL}/api/flights/routes?${params}`, {
    method: "GET",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
  });

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error("Please log in to search for flights");
    }
    throw new Error("Failed to get flight routes");
  }

  return response.json();
}

/**
 * Search for flights between two cities.
 *
 * @param {Object} params - Search parameters
 * @param {string} params.from_city - Origin city
 * @param {string} params.to_city - Destination city
 * @param {string} params.date - Travel date (YYYY-MM-DD)
 * @param {number} params.passengers - Number of passengers
 * @returns {Promise<Object>} Flight search results
 */
export async function searchFlights({ from_city, to_city, date, passengers = 1 }) {
  const response = await fetch(`${API_BASE_URL}/api/flights/search`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ from_city, to_city, date, passengers }),
  });

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error("Please log in to search for flights");
    }
    const error = await response.json();
    throw new Error(error.detail || "Failed to search flights");
  }

  return response.json();
}

/**
 * Create a flight booking.
 *
 * @param {Object} bookingData - Booking details
 * @param {number} bookingData.flight_id - Flight database ID
 * @param {string} bookingData.travel_date - Travel date (YYYY-MM-DD)
 * @param {string} bookingData.passenger_name - Passenger name
 * @param {number} bookingData.passengers - Number of passengers
 * @returns {Promise<Object>} Booking confirmation
 */
export async function createBooking(bookingData) {
  const response = await fetch(`${API_BASE_URL}/api/flights/book`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(bookingData),
  });

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error("Please log in to book flights");
    }
    const error = await response.json();
    throw new Error(error.detail || "Failed to create booking");
  }

  return response.json();
}

/**
 * Flights API client object.
 */
export const flightsClient = {
  getFlightRoutes,
  searchFlights,
  createBooking,
};
