import { useState } from 'react';
import type { Citation } from '../types';

interface Props {
  citations: Citation[];
}

export default function CitationList({ citations }: Props) {
  const [expanded, setExpanded] = useState<number | null>(null);

  if (citations.length === 0) {
    return (
      <div className="text-xs text-gray-600 italic mt-2">
        No source documents found for this response.
      </div>
    );
  }

  return (
    <div className="mt-3 space-y-1">
      <p className="text-xs text-gray-500 font-medium">Sources:</p>
      {citations.map((citation, i) => (
        <div
          key={i}
          className="border border-gray-800 rounded-lg overflow-hidden"
        >
          <button
            onClick={() => setExpanded(expanded === i ? null : i)}
            className="w-full flex items-center gap-2 px-3 py-2 text-left hover:bg-gray-800/50 transition-colors"
          >
            <span className="text-xs text-primary-400 font-medium flex-1 truncate">
              📄 {citation.document_name}
              {citation.page_number != null && ` · p.${citation.page_number}`}
              {citation.section_name && ` · ${citation.section_name}`}
            </span>
            <span className="text-xs text-gray-600 shrink-0">
              {(citation.relevance_score * 100).toFixed(0)}%
            </span>
            <span className="text-xs text-gray-600 shrink-0">
              {expanded === i ? '▲' : '▼'}
            </span>
          </button>

          {expanded === i && (
            <div className="px-3 pb-3 pt-1 bg-gray-900/50">
              <p className="text-xs text-gray-400 italic leading-relaxed">
                "{citation.excerpt}"
              </p>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
