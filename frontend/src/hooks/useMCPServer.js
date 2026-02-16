import { useState, useCallback, useRef } from 'react';
import { mcpClient } from '../api/mcpClient';

/**
 * Custom hook for MCP server connection and chat functionality
 */
export function useMCPServer() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Hello! I\'m your MCP-powered assistant. I can help you with information and check the weather in any city. Try asking "What\'s the weather in Tokyo?"',
    }
  ]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [currentStreamingContent, setCurrentStreamingContent] = useState('');
  const [error, setError] = useState(null);
  const abortControllerRef = useRef(null);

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
    }
  }, []);

  return {
    messages,
    isStreaming,
    currentStreamingContent,
    error,
    sendMessage,
    clearMessages,
    cancelRequest,
  };
}
