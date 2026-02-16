import { useEffect, useRef } from 'react';
import { ChatMessage } from './ChatMessage';

/**
 * Component for displaying the list of chat messages
 * Fixed scrolling functionality
 */
export function MessageList({ messages, streamingContent, isStreaming }) {
  const messagesEndRef = useRef(null);
  const containerRef = useRef(null);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    if (containerRef.current && messagesEndRef.current) {
      const container = containerRef.current;
      const isNearBottom = container.scrollHeight - container.scrollTop - container.clientHeight < 100;

      // Only auto-scroll if user is near bottom (within 100px)
      if (isNearBottom) {
        messagesEndRef.current.scrollIntoView({ behavior: 'smooth', block: 'end' });
      }
    }
  }, [messages, streamingContent]);

  // Handle scroll events to detect when user manually scrolls
  const handleScroll = () => {
    // This function exists to track user scroll intent if needed
    // Currently we just let the browser handle scrolling naturally
  };

  return (
    <div
      ref={containerRef}
      onScroll={handleScroll}
      className="flex-1 overflow-y-auto overflow-x-hidden custom-scrollbar"
      style={{ padding: '1rem', WebkitOverflowScrolling: 'touch' }}
    >
      <div className="flex flex-col gap-4 max-w-3xl mx-auto w-full min-h-0">
        {messages.map((message, index) => (
          <ChatMessage
            key={index}
            message={message}
            isStreaming={false}
          />
        ))}

        {/* Show streaming message if active */}
        {isStreaming && streamingContent && (
          <ChatMessage
            message={{
              role: 'assistant',
              content: streamingContent,
              timestamp: new Date(),
            }}
            isStreaming={true}
          />
        )}

        <div ref={messagesEndRef} />
      </div>
    </div>
  );
}
