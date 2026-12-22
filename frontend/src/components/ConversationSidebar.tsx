import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate, useParams } from 'react-router-dom';
import { conversationsApi, adminApi } from '../services/api';
import { queryKeys } from '../services/queryKeys';
import type { Conversation } from '../types';

export default function ConversationSidebar() {
  const { conversationId } = useParams<{ conversationId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: conversationsData } = useQuery({
    queryKey: queryKeys.conversations.list(),
    queryFn: () => conversationsApi.list(),
  });

  const { data: stats } = useQuery({
    queryKey: queryKeys.admin.stats,
    queryFn: adminApi.getStats,
    refetchInterval: 30_000,
  });

  const createMutation = useMutation({
    mutationFn: () => conversationsApi.create(),
    onSuccess: (conv) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.conversations.all });
      navigate(`/chat/${conv.id}`);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => conversationsApi.delete(id),
    onSuccess: (_data, deletedId) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.conversations.all });
      // Navigate away only if we deleted the active conversation
      if (conversationId === deletedId) {
        navigate('/chat');
      }
    },
  });

  const conversations: Conversation[] = conversationsData?.items ?? [];

  return (
    <aside className="w-64 bg-gray-950 border-r border-gray-800 flex flex-col h-full shrink-0">
      {/* Knowledge base indicator */}
      <div className="p-4 border-b border-gray-800">
        <div className="text-xs text-gray-500 mb-1">Knowledge Base</div>
        <div className="text-sm text-gray-200">
          <span className="text-primary-400 font-semibold">
            {stats?.indexed_documents ?? '—'}
          </span>{' '}
          docs ·{' '}
          <span className="text-green-400 font-semibold">
            {stats?.total_chunks ?? '—'}
          </span>{' '}
          chunks
        </div>
      </div>

      {/* New conversation button */}
      <div className="p-3">
        <button
          onClick={() => createMutation.mutate()}
          disabled={createMutation.isPending}
          className="w-full px-3 py-2 bg-primary-600 hover:bg-primary-700 text-white text-sm rounded-lg transition-colors disabled:opacity-50"
        >
          + New Conversation
        </button>
      </div>

      {/* Conversation list */}
      <div className="flex-1 overflow-y-auto px-2 pb-4 space-y-1">
        {conversations.length === 0 && (
          <p className="text-xs text-gray-600 px-3 py-2">No conversations yet.</p>
        )}
        {conversations.map((conv) => (
          <div
            key={conv.id}
            role="button"
            tabIndex={0}
            aria-current={conversationId === conv.id ? 'page' : undefined}
            onKeyDown={(e) => e.key === 'Enter' && navigate(`/chat/${conv.id}`)}
            className={`group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer transition-colors ${
              conversationId === conv.id
                ? 'bg-gray-800 text-white'
                : 'text-gray-400 hover:bg-gray-900 hover:text-gray-200'
            }`}
            onClick={() => navigate(`/chat/${conv.id}`)}
          >
            <span className="flex-1 text-sm truncate">
              {conv.title || 'New Conversation'}
            </span>
            <button
              onClick={(e) => {
                e.stopPropagation();
                deleteMutation.mutate(conv.id);
              }}
              aria-label={`Delete conversation: ${conv.title}`}
              className="opacity-0 group-hover:opacity-100 text-gray-600 hover:text-red-400 text-xs transition-opacity"
            >
              ✕
            </button>
          </div>
        ))}
      </div>
    </aside>
  );
}
