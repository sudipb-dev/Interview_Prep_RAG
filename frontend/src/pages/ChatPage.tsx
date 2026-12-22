import { useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { chatApi, conversationsApi } from '../services/api';
import { queryKeys } from '../services/queryKeys';
import type { AnswerMode, Message } from '../types';
import ConversationSidebar from '../components/ConversationSidebar';
import ChatMessageList from '../components/ChatMessageList';
import ChatInput from '../components/ChatInput';

export default function ChatPage() {
  const { conversationId } = useParams<{ conversationId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const bottomRef = useRef<HTMLDivElement>(null);

  // Load messages for the active conversation
  const { data: conversation } = useQuery({
    queryKey: queryKeys.conversations.detail(conversationId ?? ''),
    queryFn: () => conversationsApi.get(conversationId!),
    enabled: !!conversationId,
  });

  // Send a message
  const askMutation = useMutation({
    mutationFn: ({ query, mode }: { query: string; mode: AnswerMode }) =>
      chatApi.ask({
        query,
        conversation_id: conversationId,
        answer_mode: mode,
      }),
    onSuccess: (response) => {
      // If this was a new conversation, navigate to the newly created one
      if (!conversationId && response.conversation_id) {
        navigate(`/chat/${response.conversation_id}`, { replace: true });
      }
      queryClient.invalidateQueries({
        queryKey: queryKeys.conversations.detail(
          conversationId ?? response.conversation_id
        ),
      });
      queryClient.invalidateQueries({ queryKey: queryKeys.conversations.all });
    },
  });

  // Auto-scroll to the bottom when messages change or while loading
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [conversation?.messages, askMutation.isPending]);

  // Build visible messages, adding an optimistic user message while awaiting response
  const persistedMessages: Message[] = conversation?.messages ?? [];
  const optimisticMessages: Message[] =
    askMutation.isPending && askMutation.variables
      ? [
          ...persistedMessages,
          {
            id: '__optimistic__',
            role: 'user' as const,
            content: (askMutation.variables as { query: string }).query,
            created_at: new Date().toISOString(),
          },
        ]
      : persistedMessages;

  const handleSend = (query: string, mode: AnswerMode) => {
    askMutation.mutate({ query, mode });
  };

  return (
    <div className="flex h-full">
      <ConversationSidebar />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Header */}
        <div className="border-b border-gray-800 px-6 py-3 flex items-center justify-between shrink-0">
          <h2 className="text-sm font-medium text-gray-300 truncate">
            {conversation?.title || 'New Conversation'}
          </h2>
          {askMutation.isError && (
            <span className="text-xs text-red-400 shrink-0">
              {(askMutation.error as { message?: string })?.message ?? 'Request failed'}
            </span>
          )}
        </div>

        {/* Message list */}
        <ChatMessageList
          messages={optimisticMessages}
          isLoading={askMutation.isPending}
        />
        {/* Scroll anchor */}
        <div ref={bottomRef} />

        {/* Input */}
        <ChatInput onSend={handleSend} disabled={askMutation.isPending} />
      </div>
    </div>
  );
}
