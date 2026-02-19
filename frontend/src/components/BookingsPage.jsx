import { useState, useEffect } from "react";
import { useSelector, useDispatch } from "react-redux";
import { bookingsClient } from "../api/bookingsClient";
import { useNavigate, NavLink } from "react-router-dom";
import { motion } from "framer-motion";
import { ThemeToggle } from "./ThemeToggle";
import { logout, selectUser } from "../store/slices/authSlice";
import { authClient } from "../api/authClient";

/**
 * Navigation component for BookingsPage.
 */
function BookingsNavigation({ user, onLogout }) {
  return (
    <nav className="glass border-b border-white/10 sticky top-0 z-10">
      <div className="flex justify-between items-center px-4 sm:px-6 py-3 w-full">
        {/* Logo and nav links */}
        <div className="flex items-center gap-4">
          <NavLink
            to="/"
            className="flex items-center gap-2"
          >
            <h1 className="text-lg sm:text-xl font-bold gradient-text">
              MCP Chat
            </h1>
          </NavLink>
          <span className="hidden sm:inline-flex items-center gap-1.5 px-2 py-0.5 bg-green-500/20 dark:bg-green-500/20 border border-green-500/30 dark:border-green-500/30 rounded-md text-xs font-medium text-green-400">
            <span className="relative flex h-1.5 w-1.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-green-500"></span>
            </span>
            Online
          </span>
        </div>

        {/* Nav links and actions */}
        <div className="flex items-center gap-2">
          <NavLink
            to="/"
            className={({ isActive }) =>
              `px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                isActive
                  ? 'bg-purple-500/20 text-purple-400'
                  : 'text-gray-600 dark:text-gray-400 hover:bg-white/5 dark:hover:bg-white/5'
              }`
            }
          >
            Chat
          </NavLink>
          <NavLink
            to="/flights"
            className={({ isActive }) =>
              `px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                isActive
                  ? 'bg-purple-500/20 text-purple-400'
                  : 'text-gray-600 dark:text-gray-400 hover:bg-white/5 dark:hover:bg-white/5'
              }`
            }
          >
            Book Flights
          </NavLink>
          <NavLink
            to="/bookings"
            className={({ isActive }) =>
              `px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                isActive
                  ? 'bg-purple-500/20 text-purple-400'
                  : 'text-gray-600 dark:text-gray-400 hover:bg-white/5 dark:hover:bg-white/5'
              }`
            }
          >
            My Bookings
          </NavLink>

          {user && (
            <span className="hidden md:inline-block text-sm text-gray-600 dark:text-gray-300 ml-2">
              {user.first_name} {user.last_name}
            </span>
          )}
          <ThemeToggle />
          <button
            onClick={onLogout}
            className="px-3 py-1.5 bg-red-500/10 dark:bg-red-500/10 border border-red-500/20 dark:border-red-500/20 rounded-lg text-red-500 dark:text-red-400 text-sm font-medium hover:bg-red-500/20 dark:hover:bg-red-500/20 transition-all duration-200"
          >
            Logout
          </button>
        </div>
      </div>
    </nav>
  );
}

/**
 * BookingsPage component - displays user's flight bookings with pagination, search, and sort.
 */
export default function BookingsPage() {
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const user = useSelector(selectUser);
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Pagination state
  const [page, setPage] = useState(1);
  const [pagination, setPagination] = useState({
    total_count: 0,
    total_pages: 0,
    has_next: false,
    has_prev: false,
  });

  // Search and sort state
  const [search, setSearch] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [sortBy, setSortBy] = useState("booking_time");
  const [sortOrder, setSortOrder] = useState("desc");

  // Fetch bookings
  const fetchBookings = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await bookingsClient.getBookings({
        page,
        limit: 10,
        search,
        sort_by: sortBy,
        sort_order: sortOrder,
      });
      setBookings(response.bookings);
      setPagination(response.pagination);
    } catch (err) {
      if (err.message.includes("log in")) {
        navigate("/login");
        return;
      }
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBookings();
  }, [page, search, sortBy, sortOrder]);

  // Handle search submit
  const handleSearch = (e) => {
    e.preventDefault();
    setSearch(searchInput);
    setPage(1); // Reset to first page on new search
  };

  // Handle sort change
  const handleSort = (field) => {
    if (sortBy === field) {
      // Toggle order if same field
      setSortOrder(sortOrder === "asc" ? "desc" : "asc");
    } else {
      setSortBy(field);
      setSortOrder("desc");
    }
    setPage(1);
  };

  // Handle logout
  const handleLogout = async () => {
    try {
      await authClient.logout();
    } catch (err) {
      console.error("Logout error:", err);
    }
    dispatch(logout());
    navigate("/login");
  };

  // Get sort icon
  const getSortIcon = (field) => {
    if (sortBy !== field) return "⇅";
    return sortOrder === "asc" ? "↑" : "↓";
  };

  // Format date for display
  const formatDate = (dateStr) => {
    if (!dateStr) return "N/A";
    const date = new Date(dateStr);
    return date.toLocaleDateString("en-US", {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  };

  // Format date with time for booking time
  const formatDateTime = (dateStr) => {
    if (!dateStr) return "N/A";
    const date = new Date(dateStr);
    return date.toLocaleString("en-US", {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  // Format currency
  const formatCurrency = (amount) => {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    }).format(amount);
  };

  // Airline colors for badges
  const airlineColors = {
    "AI": { bg: "bg-red-100", text: "text-red-700", border: "border-red-200" },
    "6E": { bg: "bg-blue-100", text: "text-blue-700", border: "border-blue-200" },
    "SG": { bg: "bg-orange-100", text: "text-orange-700", border: "border-orange-200" },
    "UK": { bg: "bg-indigo-100", text: "text-indigo-700", border: "border-indigo-200" },
  };

  // Status colors
  const statusColors = {
    "confirmed": { bg: "bg-green-100", text: "text-green-700" },
    "pending": { bg: "bg-yellow-100", text: "text-yellow-700" },
    "cancelled": { bg: "bg-red-100", text: "text-red-700" },
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-50 via-white to-blue-50 dark:from-gray-900 dark:via-gray-800 dark:to-gray-900">
      {/* Navigation Header */}
      <BookingsNavigation user={user} onLogout={handleLogout} />

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            My Bookings
          </h1>
          <p className="mt-2 text-gray-600 dark:text-gray-400">
            View and manage your flight bookings
          </p>
        </motion.div>

        {/* Search and Filter Bar */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="mb-6 bg-white dark:bg-gray-800 rounded-xl shadow-lg p-4"
        >
          <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-4">
            <div className="flex-1">
              <input
                type="text"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search by PNR or passenger name..."
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              />
            </div>
            <button
              type="submit"
              className="px-6 py-2 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-lg hover:from-purple-700 hover:to-blue-700 transition-all duration-200 font-medium"
            >
              Search
            </button>
            {search && (
              <button
                type="button"
                onClick={() => {
                  setSearch("");
                  setSearchInput("");
                }}
                className="px-4 py-2 text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white transition-colors"
              >
                Clear
              </button>
            )}
          </form>
        </motion.div>

        {/* Loading State */}
        {loading && (
          <div className="flex justify-center items-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-4 border-purple-500 border-t-transparent"></div>
          </div>
        )}

        {/* Error State */}
        {error && !loading && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-6 text-center"
          >
            <p className="text-red-600 dark:text-red-400">{error}</p>
            <button
              onClick={fetchBookings}
              className="mt-4 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
            >
              Try Again
            </button>
          </motion.div>
        )}

        {/* No Results State */}
        {!loading && !error && bookings.length === 0 && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-white dark:bg-gray-800 rounded-xl shadow-lg p-12 text-center"
          >
            <div className="text-6xl mb-4">✈️</div>
            <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
              {search ? "No bookings found" : "No flight bookings yet"}
            </h3>
            <p className="text-gray-600 dark:text-gray-400 mb-6">
              {search
                ? "Try adjusting your search criteria"
                : "Start by searching for flights and making your first booking"}
            </p>
            {!search && (
              <button
                onClick={() => navigate("/")}
                className="px-6 py-3 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-lg hover:from-purple-700 hover:to-blue-700 transition-all duration-200 font-medium"
              >
                Search Flights
              </button>
            )}
          </motion.div>
        )}

        {/* Bookings Table */}
        {!loading && !error && bookings.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="bg-white dark:bg-gray-800 rounded-xl shadow-lg overflow-hidden"
          >
            {/* Results count */}
            <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Showing <span className="font-semibold text-gray-900 dark:text-white">{bookings.length}</span> of{" "}
                <span className="font-semibold text-gray-900 dark:text-white">{pagination.total_count}</span> bookings
              </p>
            </div>

            {/* Table */}
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50 dark:bg-gray-700">
                  <tr>
                    <th
                      onClick={() => handleSort("pnr")}
                      className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors"
                    >
                      PNR {getSortIcon("pnr")}
                    </th>
                    <th
                      onClick={() => handleSort("airline")}
                      className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors"
                    >
                      Flight {getSortIcon("airline")}
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                      Route
                    </th>
                    <th
                      onClick={() => handleSort("travel_date")}
                      className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors"
                    >
                      Travel Date {getSortIcon("travel_date")}
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                      Passenger
                    </th>
                    <th
                      onClick={() => handleSort("total_amount")}
                      className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors"
                    >
                      Amount {getSortIcon("total_amount")}
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                      Status
                    </th>
                    <th
                      onClick={() => handleSort("booking_time")}
                      className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors"
                    >
                      Booked On {getSortIcon("booking_time")}
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                  {bookings.map((booking, index) => {
                    const airlineColor = airlineColors[booking.airline_code] || {
                      bg: "bg-gray-100",
                      text: "text-gray-700",
                      border: "border-gray-200",
                    };
                    const statusColor = statusColors[booking.status] || {
                      bg: "bg-gray-100",
                      text: "text-gray-700",
                    };

                    return (
                      <tr
                        key={booking.id}
                        className="hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors"
                      >
                        {/* PNR */}
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className="text-sm font-mono font-semibold text-purple-600 dark:text-purple-400">
                            {booking.pnr}
                          </span>
                        </td>

                        {/* Flight */}
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className="flex items-center gap-3">
                            <span
                              className={`px-2 py-1 text-xs font-bold rounded ${airlineColor.bg} ${airlineColor.text} ${airlineColor.border} border`}
                            >
                              {booking.airline_code}
                            </span>
                            <div>
                              <div className="text-sm font-medium text-gray-900 dark:text-white">
                                {booking.flight_id}
                              </div>
                              <div className="text-xs text-gray-500 dark:text-gray-400">
                                {booking.airline}
                              </div>
                            </div>
                          </div>
                        </td>

                        {/* Route */}
                        <td className="px-6 py-4">
                          <div className="text-sm">
                            <div className="flex items-center gap-2">
                              <span className="font-medium text-gray-900 dark:text-white">
                                {booking.from_code}
                              </span>
                              <span className="text-gray-400">→</span>
                              <span className="font-medium text-gray-900 dark:text-white">
                                {booking.to_code}
                              </span>
                            </div>
                            <div className="text-xs text-gray-500 dark:text-gray-400">
                              {booking.departure} - {booking.arrival}
                            </div>
                          </div>
                        </td>

                        {/* Travel Date */}
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className="text-sm text-gray-900 dark:text-white">
                            {formatDate(booking.travel_date)}
                          </span>
                        </td>

                        {/* Passenger */}
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className="text-sm text-gray-900 dark:text-white">
                            {booking.passenger_name}
                          </span>
                        </td>

                        {/* Amount */}
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className="text-sm font-semibold text-gray-900 dark:text-white">
                            {formatCurrency(booking.total_amount)}
                          </span>
                        </td>

                        {/* Status */}
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span
                            className={`px-3 py-1 text-xs font-medium rounded-full ${statusColor.bg} ${statusColor.text}`}
                          >
                            {booking.status.charAt(0).toUpperCase() + booking.status.slice(1)}
                          </span>
                        </td>

                        {/* Booked On */}
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className="text-xs text-gray-500 dark:text-gray-400">
                            {formatDateTime(booking.booking_time)}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div className="px-6 py-4 border-t border-gray-200 dark:border-gray-700 flex items-center justify-between">
              <div className="text-sm text-gray-600 dark:text-gray-400">
                Page {pagination.page} of {pagination.total_pages}
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={!pagination.has_prev}
                  className="px-4 py-2 text-sm font-medium rounded-lg border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  Previous
                </button>
                <button
                  onClick={() => setPage((p) => p + 1)}
                  disabled={!pagination.has_next}
                  className="px-4 py-2 text-sm font-medium rounded-lg border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  Next
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </div>
    </div>
  );
}
