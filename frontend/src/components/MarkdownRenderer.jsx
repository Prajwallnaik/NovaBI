import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

/**
 * MarkdownRenderer — renders markdown text as beautifully styled HTML
 * with Claude-like formatting: clean headings, proper lists, bold metrics,
 * blockquote alerts, tables, and generous spacing.
 */
export default function MarkdownRenderer({ content, className = '' }) {
  if (!content) return null;

  return (
    <div className={`markdown-body ${className}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          // Headings
          h1: ({ children }) => (
            <h1 className="text-[20px] font-bold text-[#0d0d0d] mt-6 mb-3 leading-tight tracking-tight first:mt-0">
              {children}
            </h1>
          ),
          h2: ({ children }) => (
            <h2 className="text-[17px] font-semibold text-[#0d0d0d] mt-6 mb-2.5 leading-snug tracking-tight first:mt-0">
              {children}
            </h2>
          ),
          h3: ({ children }) => (
            <h3 className="text-[15px] font-semibold text-[#1a1a1a] mt-5 mb-2 leading-snug first:mt-0">
              {children}
            </h3>
          ),
          h4: ({ children }) => (
            <h4 className="text-[14px] font-semibold text-[#2d2d2d] mt-4 mb-1.5 leading-snug first:mt-0">
              {children}
            </h4>
          ),

          // Paragraphs
          p: ({ children }) => (
            <p className="text-[15px] text-[#1F1F1F] leading-[1.75] mb-3 last:mb-0">
              {children}
            </p>
          ),

          // Bold
          strong: ({ children }) => (
            <strong className="font-semibold text-[#0d0d0d]">
              {children}
            </strong>
          ),

          // Italic
          em: ({ children }) => (
            <em className="italic text-[#374151]">
              {children}
            </em>
          ),

          // Unordered lists
          ul: ({ children }) => (
            <ul className="my-2.5 ml-0 flex flex-col gap-1.5">
              {children}
            </ul>
          ),

          // Ordered lists
          ol: ({ children }) => (
            <ol className="my-2.5 ml-0 flex flex-col gap-2 list-none counter-reset-item">
              {children}
            </ol>
          ),

          // List items
          li: ({ children, ordered, index }) => (
            <li className="text-[15px] text-[#1F1F1F] leading-[1.75] pl-5 relative before:absolute before:left-0 before:text-[#9ca3af]">
              <span className="absolute left-0 top-0 text-[#6b7280] select-none">
                {ordered !== undefined ? '' : '•'}
              </span>
              <div className="[&>p]:mb-1 [&>p]:last:mb-0">{children}</div>
            </li>
          ),

          // Blockquotes (handles > [!WARNING] style alerts too)
          blockquote: ({ children }) => {
            // Extract text content to detect alert types
            const textContent = React.Children.toArray(children)
              .map(child => {
                if (typeof child === 'string') return child;
                if (child?.props?.children) {
                  const nested = React.Children.toArray(child.props.children);
                  return nested.map(n => (typeof n === 'string' ? n : n?.props?.children || '')).join('');
                }
                return '';
              })
              .join('');

            const isWarning = textContent.includes('[!WARNING]');
            const isCaution = textContent.includes('[!CAUTION]');
            const isImportant = textContent.includes('[!IMPORTANT]');
            const isNote = textContent.includes('[!NOTE]');
            const isTip = textContent.includes('[!TIP]');

            let borderColor = 'border-l-[#d1d5db]';
            let bgColor = 'bg-[#f9fafb]';

            if (isWarning) {
              borderColor = 'border-l-amber-500';
              bgColor = 'bg-amber-50/50';
            } else if (isCaution) {
              borderColor = 'border-l-rose-500';
              bgColor = 'bg-rose-50/50';
            } else if (isImportant) {
              borderColor = 'border-l-indigo-500';
              bgColor = 'bg-indigo-50/50';
            } else if (isNote) {
              borderColor = 'border-l-blue-500';
              bgColor = 'bg-blue-50/50';
            } else if (isTip) {
              borderColor = 'border-l-emerald-500';
              bgColor = 'bg-emerald-50/50';
            }

            // Clean alert markers from the rendered text
            const cleanChildren = React.Children.map(children, child => {
              if (React.isValidElement(child) && child.props?.children) {
                const cleaned = React.Children.map(child.props.children, c => {
                  if (typeof c === 'string') {
                    return c
                      .replace(/\[!WARNING\]\s*/g, '')
                      .replace(/\[!CAUTION\]\s*/g, '')
                      .replace(/\[!IMPORTANT\]\s*/g, '')
                      .replace(/\[!NOTE\]\s*/g, '')
                      .replace(/\[!TIP\]\s*/g, '');
                  }
                  return c;
                });
                return React.cloneElement(child, {}, cleaned);
              }
              return child;
            });

            return (
              <blockquote className={`border-l-[3px] ${borderColor} ${bgColor} rounded-r-lg my-3 px-4 py-3 [&>p]:mb-1 [&>p]:last:mb-0 [&>p]:text-[13px]`}>
                {cleanChildren}
              </blockquote>
            );
          },

          // Horizontal rules
          hr: () => (
            <hr className="my-5 border-t border-[#e5e7eb]" />
          ),

          // Tables
          table: ({ children }) => (
            <div className="my-4 overflow-x-auto rounded-lg border border-[#e5e7eb]">
              <table className="w-full text-[13px] border-collapse">
                {children}
              </table>
            </div>
          ),
          thead: ({ children }) => (
            <thead className="bg-[#f9fafb]">
              {children}
            </thead>
          ),
          tbody: ({ children }) => (
            <tbody className="divide-y divide-[#f3f4f6]">
              {children}
            </tbody>
          ),
          tr: ({ children }) => (
            <tr className="hover:bg-[#f9fafb] transition-colors">
              {children}
            </tr>
          ),
          th: ({ children }) => (
            <th className="px-3 py-2.5 text-left text-[12px] font-semibold text-[#374151] uppercase tracking-wider border-b border-[#e5e7eb]">
              {children}
            </th>
          ),
          td: ({ children }) => (
            <td className="px-3 py-2 text-[13px] text-[#4b5563]">
              {children}
            </td>
          ),

          // Code blocks
          code: ({ inline, children, className: codeClassName }) => {
            if (inline) {
              return (
                <code className="bg-[#f3f4f6] text-[#e11d48] text-[13px] px-1.5 py-0.5 rounded font-mono">
                  {children}
                </code>
              );
            }
            return (
              <pre className="bg-[#f9fafb] border border-[#e5e7eb] rounded-lg p-4 my-3 overflow-x-auto">
                <code className="text-[13px] text-[#1f2937] font-mono leading-relaxed">
                  {children}
                </code>
              </pre>
            );
          },

          // Links
          a: ({ href, children }) => (
            <a
              href={href}
              className="text-[#2563eb] hover:text-[#1d4ed8] underline decoration-[#2563eb]/30 hover:decoration-[#1d4ed8]/50 transition-colors"
              target="_blank"
              rel="noopener noreferrer"
            >
              {children}
            </a>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
