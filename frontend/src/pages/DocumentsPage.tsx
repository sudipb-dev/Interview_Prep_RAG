import { useQuery } from '@tanstack/react-query';
import { adminApi } from '../services/api';
import { queryKeys } from '../services/queryKeys';
import DocumentUploadPanel from '../components/DocumentUploadPanel';
import DocumentList from '../components/DocumentList';

export default function DocumentsPage() {
  const { data: stats } = useQuery({
    queryKey: queryKeys.admin.stats,
    queryFn: adminApi.getStats,
    refetchInterval: 10_000,
  });

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Document Manager</h2>
        <p className="text-gray-400 mt-1">
          Upload your interview preparation documents to build the knowledge base.
        </p>
      </div>

      {/* Stats bar */}
      {stats && (
        <div className="grid grid-cols-3 gap-4">
          <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 text-center">
            <div className="text-2xl font-bold text-primary-400">
              {stats.indexed_documents}
            </div>
            <div className="text-xs text-gray-500 mt-1">Indexed</div>
          </div>
          <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 text-center">
            <div className="text-2xl font-bold text-green-400">
              {stats.total_chunks}
            </div>
            <div className="text-xs text-gray-500 mt-1">Total Chunks</div>
          </div>
          <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 text-center">
            <div
              className={`text-2xl font-bold ${
                stats.failed_documents > 0 ? 'text-red-400' : 'text-gray-400'
              }`}
            >
              {stats.failed_documents}
            </div>
            <div className="text-xs text-gray-500 mt-1">Failed</div>
          </div>
        </div>
      )}

      <DocumentUploadPanel />
      <DocumentList />
    </div>
  );
}
