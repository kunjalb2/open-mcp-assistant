import { useEffect, useRef } from 'react';
import { ChatMessage } from './ChatMessage';

/**
 * Component for displaying the list of chat messages
 * Migrated to Tailwind CSS with custom scrollbars and auto-scroll functionality
 */
export function MessageList({ messages, streamingContent, isStreaming }) {
  const messagesEndRef = useRef(null);
  const containerRef = useRef(null);

  useEffect(() => {
    // Auto-scroll to bottom when new messages arrive
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamingContent]);

  useEffect(() => {
    // Auto-scroll during streaming
    if (isStreaming && containerRef.current) {
      containerRef.current.scrollTop = containerRef.current.scrollHeight;
    }
  }, [streamingContent, isStreaming]);

  return (
    <div className="flex-1 overflow-y-auto p-4 custom-scrollbar" ref={containerRef}>
      <div className="flex flex-col gap-4 max-w-3xl mx-auto w-full">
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
