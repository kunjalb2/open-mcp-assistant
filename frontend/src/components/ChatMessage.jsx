import { StreamingText } from './StreamingText';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeRaw from 'rehype-raw';

/**
 * Markdown content renderer with custom styling using Tailwind CSS
 * Uses @tailwindcss/typography plugin for prose classes
 */
function MarkdownContent({ content, isUser }) {
  return (
    <div className={isUser ? 'prose prose-invert max-w-none' : 'prose prose-sm dark:prose-invert max-w-none'}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeRaw]}
        components={{
          // Headings with proper spacing
          h1: ({ children }) => (
            <h1 className="text-2xl font-semibold mt-3 mb-2 leading-tight">
              {children}
            </h1>
          ),
          h2: ({ children }) => (
            <h2 className="text-xl font-semibold mt-3 mb-2 leading-tight">
              {children}
            </h2>
          ),
          h3: ({ children }) => (
            <h3 className="text-lg font-semibold mt-2 mb-1 leading-tight">
              {children}
            </h3>
          ),
          h4: ({ children }) => (
            <h4 className="text-base font-semibold mt-2 mb-1 leading-tight">
              {children}
            </h4>
          ),
          // Paragraphs with proper spacing
          p: ({ children }) => (
            <p className="my-2 leading-relaxed">
              {children}
            </p>
          ),
          // Lists with proper indentation
          ul: ({ children }) => (
            <ul className="my-2 ml-6 space-y-1 list-disc">
              {children}
            </ul>
          ),
          ol: ({ children }) => (
            <ol className="my-2 ml-6 space-y-1 list-decimal">
              {children}
            </ol>
          ),
          li: ({ children }) => (
            <li className="my-1">
              {children}
            </li>
          ),
          // Code and inline code with syntax highlighting
          code: ({ inline, className, children }) => {
            if (inline) {
              return (
                <code
                  className={`px-1.5 py-0.5 rounded text-sm font-mono ${
                    isUser
                      ? 'bg-white/20'
                      : 'bg-black/20 dark:bg-white/10'
                  }`}
                >
                  {children}
                </code>
              );
            }
            return <code>{children}</code>;
          },
          pre: ({ children }) => (
            <pre
              className={`p-4 rounded-lg overflow-x-auto my-3 font-mono text-sm leading-relaxed ${
                isUser
                  ? 'bg-white/15'
                  : 'bg-black/30 dark:bg-white/5'
              }`}
            >
              {children}
            </pre>
          ),
          // Blockquote with left border
          blockquote: ({ children }) => (
            <blockquote className="border-l-3 border-current pl-4 my-3 opacity-85">
              {children}
            </blockquote>
          ),
          // Links with hover effects
          a: ({ href, children }) => (
            <a
              href={href}
              className="underline underline-offset-2 hover:underline-offset-4 hover:opacity-100 transition-all duration-200 opacity-90"
              target="_blank"
              rel="noopener noreferrer"
            >
              {children}
            </a>
          ),
          // Tables with responsive wrapper
          table: ({ children }) => (
            <div className="overflow-x-auto my-3">
              <table className="border-collapse w-full text-sm">
                {children}
              </table>
            </div>
          ),
          thead: ({ children }) => <thead>{children}</thead>,
          tbody: ({ children }) => <tbody>{children}</tbody>,
          tr: ({ children }) => (
            <tr className="even:bg-black/5 dark:even:bg-white/5">
              {children}
            </tr>
          ),
          th: ({ children }) => (
            <th className="border border-black/20 dark:border-white/20 px-3 py-2 text-left font-semibold bg-black/10 dark:bg-white/10">
              {children}
            </th>
          ),
          td: ({ children }) => (
            <td className="border border-black/20 dark:border-white/20 px-3 py-2 text-left">
              {children}
            </td>
          ),
          // Horizontal rule
          hr: () => (
            <hr className="border-none border-t border-black/20 dark:border-white/20 my-4" />
          ),
          // Strong and emphasis
          strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
          em: ({ children }) => <em className="italic">{children}</em>,
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}

/**
 * Component for displaying a single chat message with Markdown support
 * Migrated to Tailwind CSS with glassmorphism effects and role-based styling
 */
export function ChatMessage({ message, isStreaming = false }) {
  const isUser = message.role === 'user';

  return (
    <div className={`flex flex-col gap-1 animate-slide-in ${isUser ? 'items-end' : 'items-start'}`}>
      {/* Message header with role label */}
      <div className={`flex gap-2 text-xs text-gray-500 dark:text-gray-400 ${isUser ? 'flex-row-reverse' : ''}`}>
        <span className="font-semibold">
          {isUser ? 'You' : 'MCP Assistant'}
        </span>
      </div>

      {/* Message content bubble */}
      <div
        className={`max-w-[70%] px-4 py-3 rounded-2xl leading-relaxed whitespace-pre-wrap break-words ${
          isUser
            ? 'bg-gradient-to-br from-purple-600 to-purple-700 text-white rounded-br-sm'
            : 'glass text-gray-800 dark:text-gray-200 rounded-bl-sm'
        }`}
      >
        {isStreaming ? (
          <StreamingText content={message.content} isStreaming={isStreaming} />
        ) : (
          <MarkdownContent content={message.content} isUser={isUser} />
        )}
      </div>
    </div>
  );
}
