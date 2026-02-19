import { useState, useEffect } from "react";
import { useSelector, useDispatch } from "react-redux";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { logout, selectUser } from "../store/slices/authSlice";
import { authClient } from "../api/authClient";
import { flightsClient } from "../api/flightsClient";
import BookingModal from "./BookingModal";
import Navigation from "./Navigation";


// Available cities for dropdown
const AVAILABLE_CITIES = [
  "Delhi", "Mumbai", "Ahmedabad", "Bangalore", "Chennai",
  "Hyderabad", "Kolkata", "Jaipur", "Goa", "Pune",
  "Lucknow", "Kochi", "Indore", "Nagpur", "Udaipur"
];

/**
 * FlightsPage component - search and book flights without AI.
 */
export default function FlightsPage() {
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const user = useSelector(selectUser);

  // Search form state
  const [fromCity, setFromCity] = useState("");
  const [toCity, setToCity] = useState("");
  const [date, setDate] = useState("");
  const [passengers, setPassengers] = useState(1);

  // Destinations state (for cascading dropdown)
  const [availableDestinations, setAvailableDestinations] = useState([]);
  const [loadingDestinations, setLoadingDestinations] = useState(false);

  // Results state
  const [flights, setFlights] = useState([]);
  const [searchResult, setSearchResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Booking modal state
  const [selectedFlight, setSelectedFlight] = useState(null);
  const [isBookingModalOpen, setIsBookingModalOpen] = useState(false);

  // Set default date to tomorrow
  useEffect(() => {
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    setDate(tomorrow.toISOString().split("T")[0]);
  }, []);

  // Fetch available destinations when fromCity changes
  useEffect(() => {
    const fetchDestinations = async () => {
      if (!fromCity) {
        setAvailableDestinations([]);
        setToCity("");
        return;
      }

      setLoadingDestinations(true);
      // Clear previous flight results when origin changes
      setFlights([]);
      setSearchResult(null);
      setError(null);

      try {
        const result = await flightsClient.getFlightRoutes(fromCity);
        if (result.success && result.destinations) {
          setAvailableDestinations(result.destinations);
          // Reset toCity if it's not in the available destinations
          if (toCity && !result.destinations.find(d => d.name === toCity)) {
            setToCity("");
          }
        } else {
          setAvailableDestinations([]);
          setToCity("");
        }
      } catch (err) {
        console.error("Failed to fetch destinations:", err);
        setAvailableDestinations([]);
        setToCity("");
      } finally {
        setLoadingDestinations(false);
      }
    };

    fetchDestinations();
  }, [fromCity]);

  const handleLogout = async () => {
    try {
      await authClient.logout();
    } catch (err) {
      console.error("Logout error:", err);
    }
    dispatch(logout());
    navigate("/login");
  };

  const handleSearch = async (e) => {
    e.preventDefault();

    if (!fromCity || !toCity || !date) {
      setError("Please fill in all required fields");
      return;
    }

    if (fromCity === toCity) {
      setError("Origin and destination cannot be the same");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const result = await flightsClient.searchFlights({
        from_city: fromCity,
        to_city: toCity,
        date: date,
        passengers: passengers,
      });

      setSearchResult(result);
      setFlights(result.flights || []);

      if (!result.success) {
        setError(result.error || "No flights found");
      }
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

  const handleBookClick = (flight) => {
    setSelectedFlight(flight);
    setIsBookingModalOpen(true);
  };

  const handleBookingComplete = (booking) => {
    setIsBookingModalOpen(false);
    setSelectedFlight(null);
    // Navigate to bookings page to show the new booking
    navigate("/bookings");
  };

  const handleCloseModal = () => {
    setIsBookingModalOpen(false);
    setSelectedFlight(null);
  };

  const swapCities = () => {
    const temp = fromCity;
    setFromCity(toCity);
    setToCity("");
    // Clear search results when swapping cities
    setFlights([]);
    setSearchResult(null);
    setError(null);
  };

  // Format currency
  const formatCurrency = (amount) => {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    }).format(amount);
  };

  // Format date for display
  const formatDate = (dateStr) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString("en-US", {
      year: "numeric",
      month: "long",
      day: "numeric",
      weekday: "long",
    });
  };

  // Airline colors
  const airlineColors = {
    "AI": { bg: "bg-red-100", text: "text-red-700", border: "border-red-200" },
    "6E": { bg: "bg-blue-100", text: "text-blue-700", border: "border-blue-200" },
    "SG": { bg: "bg-orange-100", text: "text-orange-700", border: "border-orange-200" },
    "UK": { bg: "bg-indigo-100", text: "text-indigo-700", border: "border-indigo-200" },
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-50 via-white to-blue-50 dark:from-gray-900 dark:via-gray-800 dark:to-gray-900">
      <Navigation user={user} onLogout={handleLogout} />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
            Book Flights
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Search and book flights across India
          </p>
        </motion.div>

        {/* Search Form */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="bg-white dark:bg-gray-800 rounded-2xl shadow-lg p-6 mb-8"
        >
          <form onSubmit={handleSearch} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {/* From City */}
            <div className="relative">
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                From
              </label>
              <select
                value={fromCity}
                onChange={(e) => setFromCity(e.target.value)}
                className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                required
              >
                <option value="">Select origin city</option>
                {AVAILABLE_CITIES.map((city) => (
                  <option key={city} value={city}>
                    {city}
                  </option>
                ))}
              </select>
            </div>

            {/* To City with Swap Button */}
            <div className="relative">
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                To
              </label>
              <div className="flex gap-2">
                <div className="flex-1 relative">
                  <select
                    value={toCity}
                    onChange={(e) => setToCity(e.target.value)}
                    disabled={!fromCity || loadingDestinations}
                    className={`w-full px-4 py-3 border rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent text-gray-900 dark:text-white disabled:opacity-50 disabled:cursor-not-allowed ${
                      !fromCity || loadingDestinations
                        ? 'bg-gray-100 dark:bg-gray-800 border-gray-200 dark:border-gray-700'
                        : 'bg-white dark:bg-gray-700 border-gray-300 dark:border-gray-600'
                    }`}
                    required
                  >
                    <option value="">
                      {loadingDestinations
                        ? "Loading destinations..."
                        : !fromCity
                        ? "Select origin city first"
                        : availableDestinations.length === 0
                        ? "No destinations available"
                        : "Select destination city"}
                    </option>
                    {availableDestinations.map((dest) => (
                      <option key={dest.name} value={dest.name}>
                        {dest.name} ({dest.code})
                      </option>
                    ))}
                  </select>
                  {loadingDestinations && (
                    <div className="absolute right-10 top-1/2 -translate-y-1/2">
                      <div className="w-4 h-4 border-2 border-purple-500 border-t-transparent rounded-full animate-spin"></div>
                    </div>
                  )}
                </div>
                <button
                  type="button"
                  onClick={swapCities}
                  disabled={!fromCity || !toCity || loadingDestinations}
                  className="px-3 py-3 bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400 rounded-lg hover:bg-purple-200 dark:hover:bg-purple-900/50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:bg-purple-100 dark:disabled:hover:bg-purple-900/30"
                  title="Swap cities"
                >
                  ⇄
                </button>
              </div>
              {fromCity && availableDestinations.length === 0 && !loadingDestinations && (
                <p className="text-xs text-amber-600 dark:text-amber-400 mt-1">
                  No flights available from {fromCity}
                </p>
              )}
            </div>

            {/* Date */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Travel Date
              </label>
              <input
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                min={new Date().toISOString().split("T")[0]}
                className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                required
              />
            </div>

            {/* Passengers */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Passengers
              </label>
              <select
                value={passengers}
                onChange={(e) => setPassengers(parseInt(e.target.value))}
                className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              >
                {[1, 2, 3, 4, 5, 6].map((num) => (
                  <option key={num} value={num}>
                    {num} {num === 1 ? "Passenger" : "Passengers"}
                  </option>
                ))}
              </select>
            </div>

            {/* Search Button */}
            <div className="md:col-span-2 lg:col-span-4">
              <button
                type="submit"
                disabled={loading}
                className="w-full px-6 py-4 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-xl hover:from-purple-700 hover:to-blue-700 transition-all duration-200 font-medium text-lg disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? "Searching..." : "Search Flights"}
              </button>
            </div>
          </form>

          {/* Error Message */}
          {error && (
            <div className="mt-4 p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-red-600 dark:text-red-400">
              {error}
            </div>
          )}
        </motion.div>

        {/* Search Results */}
        <AnimatePresence>
          {flights.length > 0 && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ delay: 0.2 }}
            >
              {/* Results Header */}
              <div className="mb-6">
                <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
                  Available Flights
                </h2>
                <p className="text-gray-600 dark:text-gray-400">
                  {searchResult?.from_city} to {searchResult?.to_city} • {formatDate(date)}
                </p>
              </div>

              {/* Flight Cards */}
              <div className="space-y-4">
                {flights.map((flight) => {
                  const airlineColor = airlineColors[flight.airline_code] || {
                    bg: "bg-gray-100",
                    text: "text-gray-700",
                    border: "border-gray-200",
                  };

                  return (
                    <motion.div
                      key={flight.id}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: flight.id * 0.05 }}
                      className="bg-white dark:bg-gray-800 rounded-xl shadow-lg hover:shadow-xl transition-shadow duration-200"
                    >
                      <div className="p-6">
                        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                          {/* Airline Info */}
                          <div className="flex items-center gap-4">
                            <span
                              className={`px-3 py-1.5 text-sm font-bold rounded-lg ${airlineColor.bg} ${airlineColor.text} ${airlineColor.border} border`}
                            >
                              {flight.airline_code}
                            </span>
                            <div>
                              <div className="font-semibold text-gray-900 dark:text-white">
                                {flight.flight_id}
                              </div>
                              <div className="text-sm text-gray-500 dark:text-gray-400">
                                {flight.airline}
                              </div>
                            </div>
                          </div>

                          {/* Route & Times */}
                          <div className="flex items-center gap-6">
                            <div className="text-center">
                              <div className="text-2xl font-bold text-gray-900 dark:text-white">
                                {flight.departure}
                              </div>
                              <div className="text-sm text-gray-500 dark:text-gray-400">
                                {flight.from_code}
                              </div>
                            </div>

                            <div className="flex flex-col items-center">
                              <div className="text-xs text-gray-500 dark:text-gray-400 mb-1">
                                {flight.duration}
                              </div>
                              <div className="w-24 h-0.5 bg-gray-300 dark:bg-gray-600 relative">
                                <div className="absolute -top-1 right-0 w-2 h-2 bg-gray-400 rounded-full"></div>
                                <div className="absolute -top-1 left-0 w-2 h-2 bg-gray-400 rounded-full"></div>
                                <svg
                                  className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-4 h-4 text-gray-400"
                                  fill="currentColor"
                                  viewBox="0 0 20 20"
                                >
                                  <path d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-11a1 1 0 10-2 0v2H7a1 1 0 100 2h2v2a1 1 0 102 0v-2h2a1 1 0 100-2h-2V7z" />
                                </svg>
                              </div>
                              <div className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                                Non-stop
                              </div>
                            </div>

                            <div className="text-center">
                              <div className="text-2xl font-bold text-gray-900 dark:text-white">
                                {flight.arrival}
                              </div>
                              <div className="text-sm text-gray-500 dark:text-gray-400">
                                {flight.to_code}
                              </div>
                            </div>
                          </div>

                          {/* Price & Book */}
                          <div className="flex flex-col items-end gap-2">
                            <div className="text-right">
                              <div className="text-2xl font-bold text-gray-900 dark:text-white">
                                {formatCurrency(flight.price)}
                              </div>
                              <div className="text-xs text-gray-500 dark:text-gray-400">
                                per person
                              </div>
                            </div>
                            <button
                              onClick={() => handleBookClick(flight)}
                              className="px-6 py-2.5 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-lg hover:from-purple-700 hover:to-blue-700 transition-all duration-200 font-medium"
                            >
                              Book Now
                            </button>
                          </div>
                        </div>
                      </div>
                    </motion.div>
                  );
                })}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Empty State */}
        {!loading && !error && flights.length === 0 && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-white dark:bg-gray-800 rounded-xl shadow-lg p-12 text-center"
          >
            <div className="text-6xl mb-4">✈️</div>
            <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
              Search for Flights
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              Enter your travel details above to find available flights
            </p>
          </motion.div>
        )}
      </div>

      {/* Booking Modal */}
      {selectedFlight && (
        <BookingModal
          flight={selectedFlight}
          travelDate={date}
          passengers={passengers}
          isOpen={isBookingModalOpen}
          onClose={handleCloseModal}
          onComplete={handleBookingComplete}
        />
      )}
    </div>
  );
}
