import { useState, useRef, useEffect } from 'react';

/**
 * Component for chat input field
 * Migrated to Tailwind CSS with auto-resize textarea, button micro-interactions, and focus states
 */
export function ChatInput({ onSendMessage, disabled, onCancel }) {
  const [input, setInput] = useState('');
  const textareaRef = useRef(null);

  useEffect(() => {
    // Focus textarea on mount
    textareaRef.current?.focus();
  }, []);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim() && !disabled) {
      onSendMessage(input.trim());
      setInput('');
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleCancel = () => {
    setInput('');
    onCancel?.();
  };

  return (
    <div className="border-t border-white/10 dark:border-white/10 p-4 bg-black/20 dark:bg-white/5">
      <form onSubmit={handleSubmit} className="max-w-7xl mx-auto flex gap-3 items-end">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={disabled ? 'Streaming response...' : 'Type your message...'}
          disabled={disabled}
          rows={1}
          className="flex-1 bg-white/5 dark:bg-white/5 border border-white/10 dark:border-white/10 rounded-xl px-4 py-3 text-gray-800 dark:text-gray-200 text-sm resize-none min-h-[44px] max-h-[120px] transition-all duration-200 focus:outline-none focus:border-purple-500/50 focus:bg-white/10 dark:focus:bg-white/10 placeholder:text-gray-500 dark:placeholder:text-gray-400 disabled:opacity-60 disabled:cursor-not-allowed"
        />
        <div className="flex gap-2">
          {disabled ? (
            <button
              type="button"
              onClick={handleCancel}
              className="px-6 py-3 rounded-xl text-sm font-semibold bg-red-500/20 dark:bg-red-500/20 text-red-400 dark:text-red-400 border border-red-500/30 dark:border-red-500/30 hover:bg-red-500/30 dark:hover:bg-red-500/30 transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-red-500/50"
            >
              Stop
            </button>
          ) : (
            <button
              type="submit"
              disabled={!input.trim()}
              className="px-6 py-3 rounded-xl text-sm font-semibold bg-gradient-to-br from-purple-600 to-purple-700 text-white border-none hover:-translate-y-0.5 hover:shadow-lg hover:shadow-purple-500/40 active:translate-y-0 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:translate-y-0 disabled:hover:shadow-none transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-purple-500/50"
            >
              Send
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
