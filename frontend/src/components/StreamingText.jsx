import { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeRaw from 'rehype-raw';

/**
 * Component for displaying streaming text with Markdown support and cursor animation
 * Migrated to Tailwind CSS with prose classes for better markdown rendering
 */
export function StreamingText({ content, isStreaming }) {
  const [displayedContent, setDisplayedContent] = useState(content);

  useEffect(() => {
    setDisplayedContent(content);
  }, [content]);

  return (
    <span className="inline">
      <div className="prose prose-sm dark:prose-invert max-w-none inline">
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          rehypePlugins={[rehypeRaw]}
          components={{
            // Inline elements for streaming
            p: ({ children }) => <span className="inline">{children}</span>,
            strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
            em: ({ children }) => <em className="italic">{children}</em>,
            code: ({ inline, children }) => {
              if (inline) {
                return (
                  <code className="px-1.5 py-0.5 rounded text-sm font-mono bg-black/20 dark:bg-white/10 text-current">
                    {children}
                  </code>
                );
              }
              return (
                <code className="block px-3 py-2 rounded-md text-sm font-mono bg-black/30 dark:bg-white/5 overflow-x-auto">
                  {children}
                </code>
              );
            },
            a: ({ href, children }) => (
              <a
                href={href}
                className="underline underline-offset-2 hover:underline-offset-4 transition-all duration-200"
                target="_blank"
                rel="noopener noreferrer"
              >
                {children}
              </a>
            ),
          }}
        >
          {displayedContent}
        </ReactMarkdown>
      </div>
      {isStreaming && (
        <span className="inline-block animate-blink ml-0.5 align-middle">
          <span className="inline-block w-0.5 h-4 bg-current" />
        </span>
      )}
    </span>
  );
}
