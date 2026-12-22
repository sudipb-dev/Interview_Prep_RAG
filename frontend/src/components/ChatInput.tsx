import { useState, type KeyboardEvent } from 'react';
import type { AnswerMode } from '../types';

interface Props {
  onSend: (query: string, mode: AnswerMode) => void;
  disabled?: boolean;
}

const ANSWER_MODES: { value: AnswerMode; label: string }[] = [
  { value: 'quick', label: 'Quick Answer' },
  { value: 'detailed', label: 'Detailed' },
  { value: 'deep_dive', label: 'Deep Dive' },
  { value: 'interview', label: 'Interview Mode' },
  { value: 'code', label: 'Code Mode' },
];

export default function ChatInput({ onSend, disabled }: Props) {
  const [query, setQuery] = useState('');
  const [mode, setMode] = useState<AnswerMode>('detailed');

  const handleSend = () => {
    if (!query.trim() || disabled) return;
    onSend(query.trim(), mode);
    setQuery('');
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="border-t border-gray-800 p-4 bg-gray-950">
      <div className="max-w-4xl mx-auto space-y-2">
        {/* Answer mode selector */}
        <div className="flex gap-2">
          <select
            value={mode}
            onChange={(e) => setMode(e.target.value as AnswerMode)}
            disabled={disabled}
            className="bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-300 focus:outline-none focus:border-primary-500 disabled:opacity-50"
          >
            {ANSWER_MODES.map((m) => (
              <option key={m.value} value={m.value}>
                {m.label}
              </option>
            ))}
          </select>
        </div>

        {/* Text input + send button */}
        <div className="flex gap-2">
          <textarea
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={disabled}
            placeholder="Ask a question about your documents… (Enter to send, Shift+Enter for newline)"
            rows={3}
            className="flex-1 bg-gray-900 border border-gray-700 rounded-xl px-4 py-3 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:border-primary-500 resize-none disabled:opacity-50"
          />
          <button
            onClick={handleSend}
            disabled={disabled || !query.trim()}
            aria-label="Send message"
            className="px-5 bg-primary-600 hover:bg-primary-700 text-white rounded-xl font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {disabled ? '…' : '→'}
          </button>
        </div>
      </div>
    </div>
  );
}
