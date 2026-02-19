import { useState, useCallback, useRef, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { mcpClient } from '../api/mcpClient';
import { approvalsClient } from '../api/approvalsClient';
import {
  addMessage,
  setStreaming,
  appendStreamingContent,
  completeStreaming,
  setError as setChatError,
  clearMessages,
  selectMessages,
} from '../store/slices/chatSlice';
import { logout } from '../store/slices/authSlice';
import { selectUser } from '../store/slices/authSlice';
import { useToast } from '../contexts/ToastContext';

const WELCOME_MESSAGE = {
  role: 'assistant',
  content: "Hello! I'm your MCP-powered assistant. I can help you with information, check the weather, search flights, and more. Try asking \"What's the weather in Tokyo?\" or \"Find flights from Ahmedabad to Delhi\" to get started!",
};

/**
 * Custom hook for MCP server connection and chat functionality
 * Includes HITL (Human-in-the-Loop) approval support
 * Messages state is managed via Redux
 */
export function useMCPServer() {
  const dispatch = useDispatch();
  const messages = useSelector(selectMessages);
  const user = useSelector(selectUser);
  const { showToast } = useToast();

  // Local state for streaming UI only
  const [currentStreamingContent, setCurrentStreamingContent] = useState('');
  const [error, setError] = useState(null);
  const [pendingApprovals, setPendingApprovals] = useState([]);
  const [approvalsNeeded, setApprovalsNeeded] = useState(false);
  const [flightOptions, setFlightOptions] = useState(null);
  const [bookingConfirmation, setBookingConfirmation] = useState(null);

  const abortControllerRef = useRef(null);
  const approvalCheckIntervalRef = useRef(null);
  const fullResponseRef = useRef('');
  const welcomeInitializedRef = useRef(false);

  // Initialize welcome message if no messages exist (run once)
  useEffect(() => {
    if (!welcomeInitializedRef.current && messages.length === 0) {
      // Check if localStorage already has messages before initializing
      const storedMessages = localStorage.getItem('chatMessages');
      if (!storedMessages || storedMessages === '[]') {
        // Create personalized welcome message
        const firstName = user?.first_name || '';
        const greeting = firstName
          ? `Hello ${firstName}! I'm your MCP-powered assistant. I can help you with information, check the weather, search flights, and more. Try asking "What's the weather in Tokyo?" or "Find flights from Ahmedabad to Delhi" to get started!`
          : WELCOME_MESSAGE.content;

        dispatch(addMessage({
          role: 'assistant',
          content: greeting,
        }));
      }
      welcomeInitializedRef.current = true;
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  /**
   * Send a message to the server
   */
  const sendMessage = useCallback(async (userMessage) => {
    if (!userMessage.trim()) return;

    // Add user message to Redux store
    dispatch(addMessage({ role: 'user', content: userMessage }));

    // Reset streaming state
    dispatch(setStreaming(true));
    setCurrentStreamingContent('');
    setError(null);
    setPendingApprovals([]);
    setApprovalsNeeded(false);
    fullResponseRef.current = '';

    // Create abort controller for this request
    abortControllerRef.current = new AbortController();

    try {
      const conversationHistory = messages.map(msg => ({
        role: msg.role,
        content: msg.content,
      }));

      await mcpClient.sendMessage(
        userMessage,
        conversationHistory,
        (chunk) => {
          fullResponseRef.current += chunk;

          // Remove structured markers from display content
          const displayContent = fullResponseRef.current
            .replace(/<!-- STRUCTURED_[A-Z_]+: .*? -->/g, '')
            .trim();

          setCurrentStreamingContent(displayContent);

          // Check for approval request marker in the stream
          if (fullResponseRef.current.includes('🔔 **Human Approval Required**')) {
            setApprovalsNeeded(true);
            startApprovalCheck();
          }

          // Check for flight options marker in real-time
          const flightDataMatch = fullResponseRef.current.match(/<!-- STRUCTURED_FLIGHT_OPTIONS: (.+?) -->/);
          if (flightDataMatch) {
            try {
              const flightData = JSON.parse(flightDataMatch[1]);
              setFlightOptions(flightData);
            } catch (e) {
              console.error('Failed to parse flight options:', e);
            }
          }

          // Check for booking confirmation marker in real-time
          const bookingDataMatch = fullResponseRef.current.match(/<!-- STRUCTURED_BOOKING_CONFIRMATION: (.+?) -->/);
          if (bookingDataMatch) {
            try {
              const bookingData = JSON.parse(bookingDataMatch[1]);
              setBookingConfirmation(bookingData);
            } catch (e) {
              console.error('Failed to parse booking confirmation:', e);
            }
          }
        }
      );

      // Final check for structured data after streaming completes
      const flightDataMatch = fullResponseRef.current.match(/<!-- STRUCTURED_FLIGHT_OPTIONS: (.+?) -->/);
      if (flightDataMatch) {
        try {
          const flightData = JSON.parse(flightDataMatch[1]);
          setFlightOptions(flightData);
        } catch (e) {
          console.error('Failed to parse flight options:', e);
        }
      }

      const bookingDataMatch = fullResponseRef.current.match(/<!-- STRUCTURED_BOOKING_CONFIRMATION: (.+?) -->/);
      if (bookingDataMatch) {
        try {
          const bookingData = JSON.parse(bookingDataMatch[1]);
          setBookingConfirmation(bookingData);
        } catch (e) {
          console.error('Failed to parse booking confirmation:', e);
        }
      }

      // Add assistant message to Redux with cleaned response
      const displayContent = fullResponseRef.current
        .replace(/<!-- STRUCTURED_[A-Z_]+: .*? -->/g, '')
        .trim();

      if (displayContent) {
        dispatch(addMessage({ role: 'assistant', content: displayContent }));
      }
    } catch (err) {
      console.error('Error sending message:', err);

      // Handle unauthorized error
      if (err.message === 'UNAUTHORIZED') {
        dispatch(logout());
        setError('Session expired. Please log in again.');
        return;
      }

      setError(err.message || 'Failed to send message');
    } finally {
      dispatch(setStreaming(false));
      dispatch(completeStreaming());
      setCurrentStreamingContent('');
      fullResponseRef.current = '';
      abortControllerRef.current = null;
      stopApprovalCheck();
    }
  }, [messages, dispatch]);

  /**
   * Clear all messages from Redux store
   */
  const handleClearMessages = useCallback(() => {
    dispatch(clearMessages());

    // Show toast notification
    showToast("Conversation cleared", "success", 2000);

    // Create personalized greeting with user's name
    const firstName = user?.first_name || 'there';
    const greeting = `Hello ${firstName}! I'm your MCP assistant. How can I help you today?`;

    dispatch(addMessage({
      role: 'assistant',
      content: greeting,
    }));
    setError(null);
  }, [dispatch, user, showToast]);

  /**
   * Cancel current request
   */
  const cancelRequest = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      dispatch(setStreaming(false));
      dispatch(completeStreaming());
      setCurrentStreamingContent('');
      fullResponseRef.current = '';
      stopApprovalCheck();
    }
  }, [dispatch]);

  /**
   * Start checking for pending approvals
   */
  const startApprovalCheck = useCallback(() => {
    stopApprovalCheck();
    checkPendingApprovals();
    approvalCheckIntervalRef.current = setInterval(() => {
      checkPendingApprovals();
    }, 2000);
  }, []);

  /**
   * Stop checking for pending approvals
   */
  const stopApprovalCheck = useCallback(() => {
    if (approvalCheckIntervalRef.current) {
      clearInterval(approvalCheckIntervalRef.current);
      approvalCheckIntervalRef.current = null;
    }
  }, []);

  /**
   * Check for pending approvals from the server
   */
  const checkPendingApprovals = useCallback(async () => {
    try {
      const data = await approvalsClient.getPendingApprovals();
      if (data.approvals && data.approvals.length > 0) {
        setPendingApprovals(data.approvals);
      } else {
        if (pendingApprovals.length > 0) {
          setPendingApprovals([]);
          setApprovalsNeeded(false);
          stopApprovalCheck();
        }
      }
    } catch (err) {
      // Handle unauthorized error silently
      if (err.message === 'UNAUTHORIZED') {
        dispatch(logout());
        return;
      }
      console.error('Error checking pending approvals:', err);
    }
  }, [pendingApprovals.length, dispatch]);

  /**
   * Handle approval completion (all approvals processed)
   */
  const handleApprovalComplete = useCallback(() => {
    setPendingApprovals([]);
    setApprovalsNeeded(false);
    stopApprovalCheck();
  }, []);

  /**
   * Handle flight selection from FlightOptionsModal
   */
  const handleFlightSelect = useCallback(async (flight) => {
    setFlightOptions(null);
    const selectionMessage = `I select flight ${flight.flight_id}`;
    await sendMessage(selectionMessage);
  }, [sendMessage]);

  /**
   * Close flight options modal without selecting
   */
  const closeFlightOptions = useCallback(() => {
    setFlightOptions(null);
  }, []);

  /**
   * Close booking confirmation modal
   */
  const closeBookingConfirmation = useCallback(() => {
    setBookingConfirmation(null);
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopApprovalCheck();
    };
  }, [stopApprovalCheck]);

  // Get streaming state from Redux
  const isStreaming = useSelector((state) => state.chat.isStreaming);

  return {
    messages,
    isStreaming,
    currentStreamingContent,
    error,
    sendMessage,
    clearMessages: handleClearMessages,
    cancelRequest,
    pendingApprovals,
    approvalsNeeded,
    handleApprovalComplete,
    flightOptions,
    handleFlightSelect,
    closeFlightOptions,
    bookingConfirmation,
    closeBookingConfirmation,
  };
}
