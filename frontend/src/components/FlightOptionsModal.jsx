import { useState } from 'react';

/**
 * FlightOptionsModal component for displaying flight search results.
 *
 * This component shows a modal with flight cards that users can select from.
 * Each card displays airline info, times, duration, and price.
 *
 * @param {Object} props - Component props
 * @param {Object} props.flightData - Flight search data
 * @param {Function} props.onSelect - Callback when user selects a flight
 * @param {Function} props.onClose - Callback to close the modal
 */
export function FlightOptionsModal({ flightData, onSelect, onClose }) {
  const [selectedFlight, setSelectedFlight] = useState(null);
  const [processing, setProcessing] = useState(false);

  const { from_city, to_city, date, day_of_week, flights } = flightData;

  const handleSelect = async (flight) => {
    setSelectedFlight(flight);
    setProcessing(true);

    // Call the onSelect callback with the selected flight
    if (onSelect) {
      await onSelect(flight);
    }

    // Close modal after a short delay
    setTimeout(() => {
      if (onClose) onClose();
    }, 500);
  };

  const airlineLogos = {
    'Air India': 'AI',
    'IndiGo': '6E',
    'SpiceJet': 'SG',
    'Vistara': 'UK',
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/50 backdrop-blur-sm animate-fade-in"
        onClick={onClose}
      />

      {/* Modal */}
      <div className="relative w-full max-w-3xl bg-white dark:bg-gray-800 rounded-2xl shadow-2xl animate-slide-up max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200 dark:border-gray-700">
          <div className="flex items-center gap-3">
            <div className="flex items-center justify-center w-10 h-10 bg-blue-100 dark:bg-blue-900/30 rounded-full">
              <svg className="w-6 h-6 text-blue-600 dark:text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
              </svg>
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-900 dark:text-gray-100">
                Flight Options
              </h2>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                {from_city} → {to_city}
              </p>
            </div>
          </div>

          {/* Close button */}
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <svg className="w-5 h-5 text-gray-500 dark:text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Date badge */}
        <div className="px-6 py-3 bg-gradient-to-r from-purple-50 to-blue-50 dark:from-purple-900/20 dark:to-blue-900/20">
          <div className="flex items-center justify-center gap-2">
            <svg className="w-5 h-5 text-purple-600 dark:text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            <span className="font-semibold text-gray-900 dark:text-gray-100">
              {day_of_week}, {date}
            </span>
          </div>
        </div>

        {/* Flight cards */}
        <div className="flex-1 overflow-y-auto custom-scrollbar px-6 py-4 space-y-3">
          {flights.map((flight, index) => {
            const isSelected = selectedFlight?.flight_id === flight.flight_id;
            const isProcessing = processing && isSelected;

            return (
              <div
                key={flight.flight_id}
                className={`relative p-4 rounded-xl border-2 transition-all ${
                  isSelected
                    ? 'border-purple-500 bg-purple-50 dark:bg-purple-900/20 ring-2 ring-purple-500/20'
                    : 'border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/50 hover:border-purple-300 dark:hover:border-purple-600'
                }`}
              >
                <div className="flex items-center gap-4">
                  {/* Index badge */}
                  <span className="flex-shrink-0 w-8 h-8 flex items-center justify-center bg-purple-100 dark:bg-purple-900/30 rounded-full text-sm font-semibold text-purple-600 dark:text-purple-400">
                    {index + 1}
                  </span>

                  {/* Airline info */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-2">
                      <div
                        className="px-2 py-0.5 rounded text-xs font-bold text-white"
                        style={{ backgroundColor: flight.airline_color || '#667eea' }}
                      >
                        {airlineLogos[flight.airline] || flight.airline_code}
                      </div>
                      <span className="font-semibold text-gray-900 dark:text-gray-100">
                        {flight.airline}
                      </span>
                      <span className="text-sm text-gray-500 dark:text-gray-400">
                        {flight.flight_id}
                      </span>
                    </div>

                    {/* Times and duration */}
                    <div className="flex items-center gap-4">
                      <div className="text-center">
                        <div className="text-lg font-semibold text-gray-900 dark:text-gray-100">
                          {flight.departure}
                        </div>
                        <div className="text-xs text-gray-500 dark:text-gray-400">
                          {flight.from_code}
                        </div>
                      </div>

                      {/* Duration bar */}
                      <div className="flex-1 flex items-center gap-2">
                        <div className="h-px flex-1 bg-gray-300 dark:bg-gray-600"></div>
                        <span className="text-xs text-gray-500 dark:text-gray-400 whitespace-nowrap">
                          {flight.duration}
                        </span>
                        <div className="h-px flex-1 bg-gray-300 dark:bg-gray-600"></div>
                      </div>

                      <div className="text-center">
                        <div className="text-lg font-semibold text-gray-900 dark:text-gray-100">
                          {flight.arrival}
                        </div>
                        <div className="text-xs text-gray-500 dark:text-gray-400">
                          {flight.to_code}
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Price and Select button */}
                  <div className="flex-shrink-0 flex flex-col items-end gap-2">
                    <div className="text-right">
                      <div className="text-2xl font-bold text-gray-900 dark:text-gray-100">
                        ₹{flight.price.toLocaleString()}
                      </div>
                      <div className="text-xs text-gray-500 dark:text-gray-400">
                        per person
                      </div>
                    </div>

                    <button
                      onClick={() => handleSelect(flight)}
                      disabled={processing}
                      className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                        isSelected
                          ? 'bg-purple-500 text-white'
                          : 'bg-purple-600 hover:bg-purple-700 text-white'
                      } disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2`}
                    >
                      {isProcessing ? (
                        <>
                          <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                          </svg>
                          Selecting...
                        </>
                      ) : (
                        <>
                          Select
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                          </svg>
                        </>
                      )}
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/50 rounded-b-2xl">
          <p className="text-sm text-gray-500 dark:text-gray-400 text-center">
            Click 'Select' to book your preferred flight
          </p>
        </div>
      </div>
    </div>
  );
}
