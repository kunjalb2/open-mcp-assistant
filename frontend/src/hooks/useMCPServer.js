import { useState, useCallback, useRef, useEffect } from 'react';
import { mcpClient } from '../api/mcpClient';
import { approvalsClient } from '../api/approvalsClient';

/**
 * Custom hook for MCP server connection and chat functionality
 * Includes HITL (Human-in-the-Loop) approval support
 */
export function useMCPServer() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Hello! I\'m your MCP-powered assistant. I can help you with information, check the weather, search flights, and more. Try asking "What\'s the weather in Tokyo?" or "Find flights from Ahmedabad to Delhi" to get started!',
    }
  ]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [currentStreamingContent, setCurrentStreamingContent] = useState('');
  const [error, setError] = useState(null);
  const [pendingApprovals, setPendingApprovals] = useState([]);
  const [approvalsNeeded, setApprovalsNeeded] = useState(false);
  const [flightOptions, setFlightOptions] = useState(null);
  const [bookingConfirmation, setBookingConfirmation] = useState(null);
  const abortControllerRef = useRef(null);
  const approvalCheckIntervalRef = useRef(null);

  /**
   * Send a message to the server
   */
  const sendMessage = useCallback(async (userMessage) => {
    if (!userMessage.trim() || isStreaming) return;

    // Add user message
    const newUserMessage = { role: 'user', content: userMessage };
    setMessages(prev => [...prev, newUserMessage]);

    // Reset streaming state
    setIsStreaming(true);
    setCurrentStreamingContent('');
    setError(null);
    setPendingApprovals([]);
    setApprovalsNeeded(false);

    // Create abort controller for this request
    abortControllerRef.current = new AbortController();

    try {
      let fullResponse = '';
      let displayResponse = '';  // Content without structured markers
      const conversationHistory = messages.map(msg => ({
        role: msg.role,
        content: msg.content,
      }));

      await mcpClient.sendMessage(
        userMessage,
        conversationHistory,
        (chunk) => {
          fullResponse += chunk;

          // Remove structured markers from display content
          // This hides the raw JSON from the user during streaming
          displayResponse = fullResponse.replace(/<!-- STRUCTURED_[A-Z_]+: .*? -->/g, '').trim();

          setCurrentStreamingContent(displayResponse);

          // Check for approval request marker in the stream
          if (fullResponse.includes('🔔 **Human Approval Required**')) {
            setApprovalsNeeded(true);
            // Start polling for pending approvals
            startApprovalCheck();
          }

          // Check for flight options marker in real-time
          const flightDataMatch = fullResponse.match(/<!-- STRUCTURED_FLIGHT_OPTIONS: (.+?) -->/);
          if (flightDataMatch) {
            try {
              const flightData = JSON.parse(flightDataMatch[1]);
              setFlightOptions(flightData);
            } catch (e) {
              console.error('Failed to parse flight options:', e);
            }
          }

          // Check for booking confirmation marker in real-time
          const bookingDataMatch = fullResponse.match(/<!-- STRUCTURED_BOOKING_CONFIRMATION: (.+?) -->/);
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
      const flightDataMatch = fullResponse.match(/<!-- STRUCTURED_FLIGHT_OPTIONS: (.+?) -->/);
      if (flightDataMatch) {
        try {
          const flightData = JSON.parse(flightDataMatch[1]);
          setFlightOptions(flightData);
        } catch (e) {
          console.error('Failed to parse flight options:', e);
        }
      }

      // Final check for booking confirmation
      const bookingDataMatch = fullResponse.match(/<!-- STRUCTURED_BOOKING_CONFIRMATION: (.+?) -->/);
      if (bookingDataMatch) {
        try {
          const bookingData = JSON.parse(bookingDataMatch[1]);
          setBookingConfirmation(bookingData);
        } catch (e) {
          console.error('Failed to parse booking confirmation:', e);
        }
      }

      // Add assistant message with cleaned response (without markers)
      const assistantMessage = { role: 'assistant', content: displayResponse };
      setMessages(prev => [...prev, assistantMessage]);
    } catch (err) {
      console.error('Error sending message:', err);
      setError(err.message || 'Failed to send message');
    } finally {
      setIsStreaming(false);
      setCurrentStreamingContent('');
      abortControllerRef.current = null;
      stopApprovalCheck();
    }
  }, [messages, isStreaming]);

  /**
   * Clear all messages
   */
  const clearMessages = useCallback(() => {
    setMessages([
      {
        role: 'assistant',
        content: 'Conversation cleared. How can I help you today?',
      }
    ]);
    setError(null);
  }, []);

  /**
   * Cancel current request
   */
  const cancelRequest = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      setIsStreaming(false);
      setCurrentStreamingContent('');
      stopApprovalCheck();
    }
  }, []);

  /**
   * Start checking for pending approvals
   */
  const startApprovalCheck = useCallback(() => {
    // Clear any existing interval
    stopApprovalCheck();

    // Check immediately
    checkPendingApprovals();

    // Then poll every 2 seconds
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
        // No pending approvals, might have all been processed
        if (pendingApprovals.length > 0) {
          setPendingApprovals([]);
          setApprovalsNeeded(false);
          stopApprovalCheck();
        }
      }
    } catch (err) {
      console.error('Error checking pending approvals:', err);
    }
  }, [pendingApprovals.length]);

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
   * Sends a message to the chat indicating the user's selection
   */
  const handleFlightSelect = useCallback(async (flight) => {
    // Close the flight options modal
    setFlightOptions(null);

    // Send a message with the user's flight selection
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

  return {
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
  };
}
