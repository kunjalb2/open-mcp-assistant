import { useState } from 'react';

/**
 * BookingConfirmationModal component for displaying flight booking confirmation.
 *
 * This component shows a modal with booking details after a flight is successfully booked.
 * Displays PNR, flight information, and booking status.
 *
 * @param {Object} props - Component props
 * @param {Object} props.bookingData - Booking confirmation data
 * @param {Function} props.onClose - Callback to close the modal
 */
export function BookingConfirmationModal({ bookingData, onClose }) {
  const [copied, setCopied] = useState(false);

  const handleCopyPNR = () => {
    navigator.clipboard.writeText(bookingData.pnr);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/50 backdrop-blur-sm animate-fade-in"
        onClick={onClose}
      />

      {/* Modal */}
      <div className="relative w-full max-w-md bg-white dark:bg-gray-800 rounded-2xl shadow-2xl animate-slide-up">
        {/* Header with success icon */}
        <div className="flex items-center justify-center px-6 py-6 border-b border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-center w-16 h-16 bg-green-100 dark:bg-green-900/30 rounded-full">
            <svg className="w-8 h-8 text-green-600 dark:text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
        </div>

        {/* Content */}
        <div className="px-6 py-4 space-y-4">
          {/* Success message */}
          <div className="text-center">
            <h2 className="text-xl font-bold text-green-600 dark:text-green-400">
              Booking Confirmed!
            </h2>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              Your flight has been successfully booked
            </p>
          </div>

          {/* PNR Card */}
          <div className="bg-gradient-to-br from-purple-50 to-blue-50 dark:from-purple-900/20 dark:to-blue-900/20 rounded-xl p-4 border border-purple-200 dark:border-purple-700">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-gray-500 dark:text-gray-400 uppercase tracking-wide">PNR Number</p>
                <p className="text-2xl font-bold text-gray-900 dark:text-gray-100 font-mono">{bookingData.pnr}</p>
              </div>
              <button
                onClick={handleCopyPNR}
                className="p-2 hover:bg-white/50 dark:hover:bg-white/10 rounded-lg transition-colors"
                title="Copy PNR"
              >
                {copied ? (
                  <svg className="w-5 h-5 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                ) : (
                  <svg className="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                  </svg>
                )}
              </button>
            </div>
          </div>

          {/* Flight Details */}
          <div className="space-y-3">
            {/* Airline and Flight */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div
                  className="px-2 py-0.5 rounded text-xs font-bold text-white"
                  style={{ backgroundColor: bookingData.airline_color || '#667eea' }}
                >
                  {bookingData.airline_code || bookingData.airline?.substring(0, 2)}
                </div>
                <span className="font-semibold text-gray-900 dark:text-gray-100">
                  {bookingData.airline}
                </span>
              </div>
              <span className="text-sm text-gray-500 dark:text-gray-400">
                {bookingData.flight_id}
              </span>
            </div>

            {/* Route */}
            <div className="flex items-center gap-3">
              <div className="text-center flex-1">
                <p className="text-xs text-gray-500 dark:text-gray-400">From</p>
                <p className="text-lg font-semibold text-gray-900 dark:text-gray-100">
                  {bookingData.from_city}
                </p>
                <p className="text-xs text-gray-500 dark:text-gray-400">
                  {bookingData.from_code}
                </p>
              </div>

              <div className="flex items-center">
                <div className="h-px flex-1 w-12 bg-gray-300 dark:bg-gray-600"></div>
                <svg className="w-6 h-6 text-purple-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2z" />
                </svg>
                <div className="h-px flex-1 w-12 bg-gray-300 dark:bg-gray-600"></div>
              </div>

              <div className="text-center flex-1">
                <p className="text-xs text-gray-500 dark:text-gray-400">To</p>
                <p className="text-lg font-semibold text-gray-900 dark:text-gray-100">
                  {bookingData.to_city}
                </p>
                <p className="text-xs text-gray-500 dark:text-gray-400">
                  {bookingData.to_code}
                </p>
              </div>
            </div>

            {/* Date */}
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-500 dark:text-gray-400">Travel Date</span>
              <span className="font-semibold text-gray-900 dark:text-gray-100">
                {bookingData.formatted_date}
              </span>
            </div>

            {/* Passengers */}
            {bookingData.passengers && (
              <div className="flex items-center justify-between text-sm">
                <span className="text-gray-500 dark:text-gray-400">Passengers</span>
                <span className="font-semibold text-gray-900 dark:text-gray-100">
                  {bookingData.passengers}
                </span>
              </div>
            )}
          </div>

          {/* Status Badge */}
          <div className="flex items-center justify-center gap-2 px-4 py-2 bg-green-50 dark:bg-green-900/20 rounded-lg">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-green-500"></span>
            </span>
            <span className="text-sm font-medium text-green-700 dark:text-green-400">
              Confirmed
            </span>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-gray-200 dark:border-gray-700">
          <button
            onClick={onClose}
            className="w-full px-4 py-3 bg-gradient-to-r from-purple-600 to-purple-700 hover:from-purple-700 hover:to-purple-800 text-white rounded-lg font-medium transition-all"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
