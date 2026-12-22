import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { documentsApi } from '../services/api';
import { queryKeys } from '../services/queryKeys';
import type { DocumentSummary, ProcessingStatus } from '../types';

const STATUS_COLORS: Record<ProcessingStatus, string> = {
  uploaded: 'bg-gray-800 text-gray-400',
  queued: 'bg-yellow-900 text-yellow-400',
  processing: 'bg-blue-900 text-blue-400',
  embedding: 'bg-purple-900 text-purple-400',
  indexed: 'bg-green-900 text-green-400',
  failed: 'bg-red-900 text-red-400',
  deleted: 'bg-gray-900 text-gray-600',
};

/** Determine whether a status is still in progress (needs polling). */
const IN_PROGRESS_STATUSES: ProcessingStatus[] = [
  'uploaded',
  'queued',
  'processing',
  'embedding',
];

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function DocumentList() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);

  const { data, isLoading, error } = useQuery({
    queryKey: queryKeys.documents.list({ search, status: statusFilter }),
    queryFn: () =>
      documentsApi.list({
        search: search || undefined,
        status: statusFilter || undefined,
      }),
    // Poll while any document is in a non-terminal state
    refetchInterval: (query) => {
      const items = query.state.data?.items;
      const hasInProgress = items?.some((d: DocumentSummary) =>
        IN_PROGRESS_STATUSES.includes(d.processing_status)
      );
      return hasInProgress ? 3000 : false;
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => documentsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.documents.all });
      setDeleteConfirm(null);
    },
  });

  const reprocessMutation = useMutation({
    mutationFn: (id: string) => documentsApi.reprocess(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.documents.all });
    },
  });

  if (isLoading) {
    return (
      <div className="space-y-3">
        {[1, 2, 3].map((i) => (
          <div
            key={i}
            className="bg-gray-900 rounded-lg h-16 animate-pulse border border-gray-800"
          />
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-900/20 border border-red-800 rounded-lg p-4 text-red-400">
        Failed to load documents. Check that the backend is running.
      </div>
    );
  }

  const documents: DocumentSummary[] = data?.items ?? [];

  return (
    <div className="space-y-4">
      {/* Filters */}
      <div className="flex gap-3">
        <input
          type="text"
          placeholder="Search by filename…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="flex-1 bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:border-primary-500"
        />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-primary-500"
        >
          <option value="">All statuses</option>
          <option value="indexed">Indexed</option>
          <option value="processing">Processing</option>
          <option value="failed">Failed</option>
        </select>
      </div>

      {/* Document list */}
      {documents.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <p className="text-4xl mb-3">📂</p>
          <p>No documents yet. Upload your first document above.</p>
        </div>
      ) : (
        <div className="space-y-2">
          {documents.map((doc) => (
            <div
              key={doc.id}
              className="bg-gray-900 border border-gray-800 rounded-lg p-4 flex items-center gap-4"
            >
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-gray-200 font-medium truncate">
                    {doc.filename}
                  </span>
                  <span
                    className={`text-xs px-2 py-0.5 rounded-full shrink-0 ${
                      STATUS_COLORS[doc.processing_status]
                    }`}
                  >
                    {doc.processing_status}
                  </span>
                </div>
                <div className="text-xs text-gray-500 mt-1">
                  {doc.file_type.toUpperCase()} · {formatBytes(doc.file_size)}
                  {doc.total_chunks > 0 && ` · ${doc.total_chunks} chunks`}
                  {doc.error_message && (
                    <span className="text-red-400 ml-2">
                      Error: {doc.error_message.slice(0, 60)}
                    </span>
                  )}
                </div>
              </div>

              {/* Actions */}
              <div className="flex items-center gap-2 shrink-0">
                {doc.processing_status === 'failed' && (
                  <button
                    onClick={() => reprocessMutation.mutate(doc.id)}
                    disabled={reprocessMutation.isPending}
                    className="text-xs px-3 py-1.5 bg-yellow-900/50 text-yellow-400 rounded hover:bg-yellow-900 transition-colors disabled:opacity-50"
                  >
                    Reprocess
                  </button>
                )}

                {deleteConfirm === doc.id ? (
                  <div className="flex gap-1">
                    <button
                      onClick={() => deleteMutation.mutate(doc.id)}
                      disabled={deleteMutation.isPending}
                      className="text-xs px-2 py-1 bg-red-900 text-red-300 rounded hover:bg-red-800 disabled:opacity-50"
                    >
                      Confirm
                    </button>
                    <button
                      onClick={() => setDeleteConfirm(null)}
                      className="text-xs px-2 py-1 bg-gray-800 text-gray-400 rounded hover:bg-gray-700"
                    >
                      Cancel
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={() => setDeleteConfirm(doc.id)}
                    className="text-xs px-3 py-1.5 bg-gray-800 text-gray-400 rounded hover:bg-gray-700 hover:text-red-400 transition-colors"
                  >
                    Delete
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
