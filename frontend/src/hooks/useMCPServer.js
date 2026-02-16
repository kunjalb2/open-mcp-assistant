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
      content: 'Hello! I\'m your MCP-powered assistant. I can help you with information, check the weather, and more. Try asking "What\'s the weather in Tokyo?" or "Send an email to john@example.com" to see the approval feature!',
    }
  ]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [currentStreamingContent, setCurrentStreamingContent] = useState('');
  const [error, setError] = useState(null);
  const [pendingApprovals, setPendingApprovals] = useState([]);
  const [approvalsNeeded, setApprovalsNeeded] = useState(false);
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
      const conversationHistory = messages.map(msg => ({
        role: msg.role,
        content: msg.content,
      }));

      await mcpClient.sendMessage(
        userMessage,
        conversationHistory,
        (chunk) => {
          fullResponse += chunk;
          setCurrentStreamingContent(fullResponse);

          // Check for approval request marker in the stream
          if (fullResponse.includes('🔔 **Human Approval Required**')) {
            setApprovalsNeeded(true);
            // Start polling for pending approvals
            startApprovalCheck();
          }
        }
      );

      // Add assistant message with full response
      const assistantMessage = { role: 'assistant', content: fullResponse };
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
  };
}
