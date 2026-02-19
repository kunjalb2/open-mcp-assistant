import { useState, useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { useMCPServer } from './hooks/useMCPServer';
import { MessageList } from './components/MessageList';
import { ChatInput } from './components/ChatInput';
import { ApprovalPopup } from './components/ApprovalPopup';
import { FlightOptionsModal } from './components/FlightOptionsModal';
import { BookingConfirmationModal } from './components/BookingConfirmationModal';
import { LoginForm } from './components/LoginForm';
import { RegisterForm } from './components/RegisterForm';
import BookingsPage from './components/BookingsPage';
import FlightsPage from './components/FlightsPage';
import Navigation from './components/Navigation';
import { logout, selectUser, selectIsAuthenticated } from './store/slices/authSlice';
import { authClient } from './api/authClient';

/**
 * Chat page component with the main chat interface.
 */
function ChatPage({ mcphooks, user, onLogout }) {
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
  } = mcphooks;

  return (
    <div className="flex flex-col h-screen overflow-hidden bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-950 transition-colors duration-300">
      {/* Header with navigation */}
      <Navigation
        user={user}
        onLogout={onLogout}
        isStreaming={isStreaming}
        onClearChat={clearMessages}
      />

      {/* Error banner */}
      {error && (
        <div className="flex items-center gap-2 px-6 py-3 bg-red-500/10 dark:bg-red-500/10 border-t border-red-500/20 dark:border-red-500/20 text-red-400 dark:text-red-400 text-sm">
          <span className="text-base">⚠️</span>
          {error}
        </div>
      )}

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

/**
 * Auth page component for login and registration.
 * Shows Login on left, Register on right (side-by-side layout).
 */
function AuthPage() {
  return (
    <div className="min-h-screen flex flex-col bg-gradient-to-br from-purple-50 via-indigo-50 to-blue-50 dark:from-gray-900 dark:via-purple-900/20 dark:to-indigo-900/20 transition-colors duration-300">
      {/* Logo and title */}
      <div className="text-center py-8">
        <h1 className="text-4xl font-bold gradient-text mb-2">MCP Chat</h1>
        <p className="text-gray-600 dark:text-gray-400">
          AI-powered chat with flight booking, tools, and more
        </p>
      </div>

      {/* Side-by-side Login and Register forms - Full Width */}
      <div className="flex-1 px-4 pb-8">
        <div className="max-w-7xl mx-auto w-full grid grid-cols-1 md:grid-cols-2 gap-6 h-full">
          {/* Login Section - Left */}
          <div className="glass rounded-2xl shadow-xl p-8 flex flex-col">
            <div className="text-center mb-6">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-gradient-to-r from-purple-500 to-indigo-500 flex items-center justify-center">
                <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 16l-4-4m0 0l4-4m-4 4h14" />
                </svg>
              </div>
              <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
                Sign In
              </h2>
              <p className="text-gray-600 dark:text-gray-400">
                Welcome back! Please sign in to your account.
              </p>
            </div>
            <div className="flex-1">
              <LoginForm />
            </div>
          </div>

          {/* Register Section - Right */}
          <div className="glass rounded-2xl shadow-xl p-8 flex flex-col">
            <div className="text-center mb-6">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-gradient-to-r from-indigo-500 to-blue-500 flex items-center justify-center">
                <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                </svg>
              </div>
              <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
                Create Account
              </h2>
              <p className="text-gray-600 dark:text-gray-400">
                Join us today and get started with MCP Chat.
              </p>
            </div>
            <div className="flex-1">
              <RegisterForm />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/**
 * Main App component for MCP Chat Application
 */
export default function App() {
  const isAuthenticated = useSelector(selectIsAuthenticated);
  const user = useSelector(selectUser);
  const dispatch = useDispatch();

  const mcphooks = useMCPServer();

  const handleLogout = async () => {
    try {
      await authClient.logout();
    } catch (err) {
      console.error('Logout error:', err);
    }
    dispatch(logout());
  };

  // Show auth page if not authenticated
  if (!isAuthenticated) {
    return <AuthPage />;
  }

  // Show router with authenticated routes
  return (
    <Router>
      <Routes>
        <Route
          path="/"
          element={
            <ChatPage mcphooks={mcphooks} user={user} onLogout={handleLogout} />
          }
        />
        <Route path="/flights" element={<FlightsPage />} />
        <Route path="/bookings" element={<BookingsPage />} />
      </Routes>
    </Router>
  );
}
