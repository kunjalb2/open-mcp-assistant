import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { flightsClient } from "../api/flightsClient";

/**
 * BookingModal component - modal for entering passenger details and confirming booking.
 */
export default function BookingModal({ flight, travelDate, passengers, isOpen, onClose, onComplete }) {
  const [passengerName, setPassengerName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [step, setStep] = useState("details"); // details, confirming, success

  // Reset state when modal opens/closes
  useEffect(() => {
    if (isOpen) {
      setStep("details");
      setPassengerName("");
      setEmail("");
      setPhone("");
      setError(null);
    }
  }, [isOpen]);

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!passengerName.trim()) {
      setError("Please enter passenger name");
      return;
    }

    setStep("confirming");
  };

  const handleConfirmBooking = async () => {
    setLoading(true);
    setError(null);

    try {
      const booking = await flightsClient.createBooking({
        flight_id: flight.id,
        travel_date: travelDate,
        passenger_name: passengerName,
        passengers: passengers,
      });

      setStep("success");

      // Auto-close after 2 seconds and navigate to bookings
      setTimeout(() => {
        onComplete(booking);
      }, 2000);
    } catch (err) {
      setError(err.message);
      setStep("details");
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (amount) => {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    }).format(amount);
  };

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

  const airlineColor = airlineColors[flight.airline_code] || {
    bg: "bg-gray-100",
    text: "text-gray-700",
    border: "border-gray-200",
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/50 backdrop-blur-sm z-40"
          />

          {/* Modal */}
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <motion.div
              initial={{ opacity: 0, scale: 0.9, y: 20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.9, y: 20 }}
              transition={{ type: "spring", damping: 25, stiffness: 300 }}
              className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl w-full max-w-lg max-h-[90vh] overflow-hidden"
            >
              {/* Header */}
              <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700 flex justify-between items-center">
                <h2 className="text-xl font-bold text-gray-900 dark:text-white">
                  {step === "success" ? "Booking Confirmed!" : "Complete Your Booking"}
                </h2>
                {step !== "success" && (
                  <button
                    onClick={onClose}
                    className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
                  >
                    <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                )}
              </div>

              {/* Content */}
              <div className="p-6">
                {step === "details" && (
                  <>
                    {/* Flight Summary */}
                    <div className="mb-6 p-4 bg-gray-50 dark:bg-gray-700/50 rounded-xl">
                      <div className="flex items-center gap-3 mb-3">
                        <span className={`px-2 py-1 text-xs font-bold rounded ${airlineColor.bg} ${airlineColor.text} ${airlineColor.border} border`}>
                          {flight.airline_code}
                        </span>
                        <span className="font-semibold text-gray-900 dark:text-white">
                          {flight.flight_id}
                        </span>
                      </div>

                      <div className="flex items-center justify-between">
                        <div className="text-center">
                          <div className="text-lg font-bold text-gray-900 dark:text-white">
                            {flight.departure}
                          </div>
                          <div className="text-sm text-gray-500 dark:text-gray-400">
                            {flight.from_code}
                          </div>
                        </div>

                        <div className="flex flex-col items-center px-4">
                          <div className="text-xs text-gray-500 dark:text-gray-400 mb-1">
                            {flight.duration}
                          </div>
                          <div className="w-20 h-0.5 bg-gray-300 dark:bg-gray-600 relative">
                            <div className="absolute -top-1 left-0 w-1.5 h-1.5 bg-gray-400 rounded-full"></div>
                            <div className="absolute -top-1 right-0 w-1.5 h-1.5 bg-gray-400 rounded-full"></div>
                            <svg
                              className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-3 h-3 text-gray-400"
                              fill="currentColor"
                              viewBox="0 0 20 20"
                            >
                              <path d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-11a1 1 0 10-2 0v2H7a1 1 0 100 2h2v2a1 1 0 102 0v-2h2a1 1 0 100-2h-2V7z" />
                            </svg>
                          </div>
                        </div>

                        <div className="text-center">
                          <div className="text-lg font-bold text-gray-900 dark:text-white">
                            {flight.arrival}
                          </div>
                          <div className="text-sm text-gray-500 dark:text-gray-400">
                            {flight.to_code}
                          </div>
                        </div>
                      </div>

                      <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-600 flex justify-between text-sm">
                        <span className="text-gray-600 dark:text-gray-400">{formatDate(travelDate)}</span>
                        <span className="text-gray-600 dark:text-gray-400">{passengers} Passenger(s)</span>
                      </div>
                    </div>

                    {/* Passenger Details Form */}
                    <form onSubmit={handleSubmit} className="space-y-4">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                          Passenger Name *
                        </label>
                        <input
                          type="text"
                          value={passengerName}
                          onChange={(e) => setPassengerName(e.target.value)}
                          placeholder="Enter full name"
                          className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                          required
                        />
                      </div>

                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                            Email (Optional)
                          </label>
                          <input
                            type="email"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            placeholder="email@example.com"
                            className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                          />
                        </div>
                        <div>
                          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                            Phone (Optional)
                          </label>
                          <input
                            type="tel"
                            value={phone}
                            onChange={(e) => setPhone(e.target.value)}
                            placeholder="+91 XXXXX XXXXX"
                            className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                          />
                        </div>
                      </div>

                      {/* Error Message */}
                      {error && (
                        <div className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-red-600 dark:text-red-400 text-sm">
                          {error}
                        </div>
                      )}

                      {/* Price Summary */}
                      <div className="p-4 bg-purple-50 dark:bg-purple-900/20 rounded-xl">
                        <div className="flex justify-between items-center">
                          <span className="text-gray-600 dark:text-gray-400">Total Amount</span>
                          <span className="text-2xl font-bold text-gray-900 dark:text-white">
                            {formatCurrency(flight.price * passengers)}
                          </span>
                        </div>
                        <div className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                          {formatCurrency(flight.price)} × {passengers} passenger(s)
                        </div>
                      </div>

                      {/* Submit Button */}
                      <button
                        type="submit"
                        className="w-full px-6 py-4 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-xl hover:from-purple-700 hover:to-blue-700 transition-all duration-200 font-medium text-lg"
                      >
                        Continue to Payment
                      </button>
                    </form>
                  </>
                )}

                {step === "confirming" && (
                  <div className="text-center py-8">
                    <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-purple-100 dark:bg-purple-900/30 flex items-center justify-center">
                      <svg className="w-8 h-8 text-purple-600 dark:text-purple-400 animate-spin" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                      </svg>
                    </div>
                    <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
                      Confirming your booking...
                    </h3>
                    <p className="text-gray-600 dark:text-gray-400">
                      Please wait while we process your booking
                    </p>
                  </div>
                )}

                {step === "success" && (
                  <div className="text-center py-8">
                    <div className="w-20 h-20 mx-auto mb-4 rounded-full bg-green-100 dark:bg-green-900/30 flex items-center justify-center">
                      <svg className="w-10 h-10 text-green-600 dark:text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                    </div>
                    <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
                      Booking Confirmed!
                    </h3>
                    <p className="text-gray-600 dark:text-gray-400 mb-4">
                      Your flight has been booked successfully
                    </p>
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      Redirecting to your bookings...
                    </p>
                  </div>
                )}
              </div>

              {/* Footer for confirming step */}
              {step === "confirming" && (
                <div className="px-6 py-4 border-t border-gray-200 dark:border-gray-700">
                  <button
                    onClick={() => setStep("details")}
                    disabled={loading}
                    className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors disabled:opacity-50"
                  >
                    Go Back
                  </button>
                </div>
              )}

              {step === "confirming" && (
                <div className="px-6 pb-4">
                  <button
                    onClick={handleConfirmBooking}
                    disabled={loading}
                    className="w-full px-6 py-4 bg-gradient-to-r from-green-600 to-green-700 text-white rounded-xl hover:from-green-700 hover:to-green-800 transition-all duration-200 font-medium text-lg disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {loading ? "Processing..." : "Confirm Booking"}
                  </button>
                </div>
              )}
            </motion.div>
          </div>
        </>
      )}
    </AnimatePresence>
  );
}
