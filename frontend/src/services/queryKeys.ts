export const queryKeys = {
  documents: {
    all: ['documents'] as const,
    list: (params?: Record<string, unknown>) => ['documents', 'list', params] as const,
    detail: (id: string) => ['documents', 'detail', id] as const,
    status: (id: string) => ['documents', 'status', id] as const,
    chunks: (id: string) => ['documents', 'chunks', id] as const,
  },
  conversations: {
    all: ['conversations'] as const,
    list: () => ['conversations', 'list'] as const,
    detail: (id: string) => ['conversations', 'detail', id] as const,
  },
  admin: {
    stats: ['admin', 'stats'] as const,
  },
} as const;
