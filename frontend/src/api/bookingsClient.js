/** API client for bookings endpoints. */

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

/**
 * Get bookings for the current user with pagination, search, and sort.
 *
 * @param {Object} params - Query parameters
 * @param {number} params.page - Page number (1-indexed)
 * @param {number} params.limit - Items per page
 * @param {string} params.search - Search query
 * @param {string} params.sort_by - Field to sort by
 * @param {string} params.sort_order - Sort order (asc or desc)
 * @returns {Promise<Object>} Bookings response with pagination metadata
 */
export async function getBookings({
  page = 1,
  limit = 10,
  search = "",
  sort_by = "booking_time",
  sort_order = "desc",
} = {}) {
  const params = new URLSearchParams({
    page: page.toString(),
    limit: limit.toString(),
    search,
    sort_by,
    sort_order,
  });

  const response = await fetch(`${API_BASE_URL}/api/bookings?${params}`, {
    method: "GET",
    credentials: "include", // Include cookies for auth
    headers: {
      "Content-Type": "application/json",
    },
  });

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error("Please log in to view your bookings");
    }
    throw new Error(`Failed to fetch bookings: ${response.statusText}`);
  }

  return response.json();
}

/**
 * Bookings API client object.
 */
export const bookingsClient = {
  getBookings,
};
