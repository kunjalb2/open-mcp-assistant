import { useMCPServer } from './hooks/useMCPServer';
import { MessageList } from './components/MessageList';
import { ChatInput } from './components/ChatInput';
import { ThemeToggle } from './components/ThemeToggle';
import { ApprovalPopup } from './components/ApprovalPopup';
import { FlightOptionsModal } from './components/FlightOptionsModal';
import { BookingConfirmationModal } from './components/BookingConfirmationModal';

/**
 * Main App component for MCP Chat Application
 * Migrated to Tailwind CSS with header, gradient logo, status badge, error banner, and theme toggle integration
 */
export default function App() {
  const {
    messages,
    isStreaming,
    currentStreamingContent,
    error,
    sendMessage,
    clearMessages,
    cancelRequest,
    pendingApprovals,
    approvalsNeeded,
    handleApprovalComplete,
    flightOptions,
    handleFlightSelect,
    closeFlightOptions,
    bookingConfirmation,
    closeBookingConfirmation,
  } = useMCPServer();

  return (
    <div className="flex flex-col h-screen bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-950 transition-colors duration-300">
      {/* Header with glassmorphism effect */}
      <header className="glass border-b border-white/10 flex-shrink-0">
        <div className="flex justify-between items-center px-6 py-4 max-w-6xl mx-auto w-full">
          {/* Header left: Logo and status */}
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold gradient-text">
              MCP Chat
            </h1>
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 bg-green-500/20 dark:bg-green-500/20 border border-green-500/30 dark:border-green-500/30 rounded-md text-xs font-medium text-green-400 dark:text-green-400">
              <span className="relative flex h-1.5 w-1.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-green-500"></span>
              </span>
              Online
            </span>
          </div>

          {/* Header right: Theme toggle and clear button */}
          <div className="flex gap-2">
            <ThemeToggle />
            <button
              onClick={clearMessages}
              disabled={isStreaming}
              className="px-4 py-2 bg-white/5 dark:bg-white/5 border border-white/10 dark:border-white/10 rounded-lg text-gray-700 dark:text-gray-300 text-sm font-medium hover:bg-white/10 dark:hover:bg-white/10 hover:border-white/20 dark:hover:border-white/20 transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-purple-500/50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Clear Chat
            </button>
          </div>
        </div>

        {/* Error banner */}
        {error && (
          <div className="flex items-center gap-2 px-6 py-3 bg-red-500/10 dark:bg-red-500/10 border-t border-red-500/20 dark:border-red-500/20 text-red-400 dark:text-red-400 text-sm">
            <span className="text-base">⚠️</span>
            {error}
          </div>
        )}
      </header>

      {/* Main content area */}
      <main className="flex-1 flex flex-col min-h-0">
        <MessageList
          messages={messages}
          streamingContent={currentStreamingContent}
          isStreaming={isStreaming}
        />
      </main>

      {/* Footer with chat input */}
      <footer className="flex-shrink-0">
        <ChatInput
          onSendMessage={sendMessage}
          disabled={isStreaming}
          onCancel={cancelRequest}
        />
      </footer>

      {/* Approval popup for HITL */}
      {approvalsNeeded && pendingApprovals.length > 0 && (
        <ApprovalPopup
          approvals={pendingApprovals}
          onComplete={handleApprovalComplete}
        />
      )}

      {/* Flight options modal */}
      {flightOptions && (
        <FlightOptionsModal
          flightData={flightOptions}
          onSelect={handleFlightSelect}
          onClose={closeFlightOptions}
        />
      )}

      {/* Booking confirmation modal */}
      {bookingConfirmation && (
        <BookingConfirmationModal
          bookingData={bookingConfirmation}
          onClose={closeBookingConfirmation}
        />
      )}
    </div>
  );
}
