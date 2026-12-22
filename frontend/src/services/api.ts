import axios, { AxiosError } from 'axios';
import type {
  ChatResponse,
  AnswerMode,
  Conversation,
  ConversationDetail,
  DocumentSummary,
  PagedResponse,
  KnowledgeBaseStats,
} from '../types';

const BASE_URL = '/api/v1';

export const apiClient = axios.create({
  baseURL: BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Error handling interceptor
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.data) {
      return Promise.reject(error.response.data);
    }
    return Promise.reject({ error_code: 'NETWORK_ERROR', message: error.message });
  }
);

// Document API
export const documentsApi = {
  upload: async (file: File, category?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    if (category) formData.append('category', category);
    const { data } = await apiClient.post('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  bulkUpload: async (files: File[]) => {
    const formData = new FormData();
    files.forEach((file) => formData.append('files', file));
    const { data } = await apiClient.post('/documents/bulk-upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  list: async (params?: { page?: number; page_size?: number; status?: string; search?: string }): Promise<PagedResponse<DocumentSummary>> => {
    const { data } = await apiClient.get('/documents', { params });
    return data;
  },

  get: async (id: string): Promise<DocumentSummary> => {
    const { data } = await apiClient.get(`/documents/${id}`);
    return data;
  },

  getStatus: async (id: string) => {
    const { data } = await apiClient.get(`/documents/${id}/status`);
    return data;
  },

  getChunks: async (id: string, params?: { page?: number; page_size?: number }) => {
    const { data } = await apiClient.get(`/documents/${id}/chunks`, { params });
    return data;
  },

  reprocess: async (id: string) => {
    const { data } = await apiClient.post(`/documents/${id}/reprocess`);
    return data;
  },

  delete: async (id: string) => {
    const { data } = await apiClient.delete(`/documents/${id}`);
    return data;
  },
};

// Chat API
export const chatApi = {
  ask: async (params: {
    query: string;
    conversation_id?: string;
    answer_mode?: AnswerMode;
    filters?: Record<string, string>;
  }): Promise<ChatResponse> => {
    const { data } = await apiClient.post('/chat/ask', params);
    return data;
  },
};

// Conversations API
export const conversationsApi = {
  list: async (params?: { page?: number; page_size?: number }): Promise<PagedResponse<Conversation>> => {
    const { data } = await apiClient.get('/conversations', { params });
    return data;
  },

  create: async (title?: string): Promise<Conversation> => {
    const { data } = await apiClient.post('/conversations', { title: title || 'New Conversation' });
    return data;
  },

  get: async (id: string): Promise<ConversationDetail> => {
    const { data } = await apiClient.get(`/conversations/${id}`);
    return data;
  },

  delete: async (id: string) => {
    const { data } = await apiClient.delete(`/conversations/${id}`);
    return data;
  },
};

// Admin API
export const adminApi = {
  getStats: async (): Promise<KnowledgeBaseStats> => {
    const { data } = await apiClient.get('/admin/knowledge-base/stats');
    return data;
  },
};

// Health API
export const healthApi = {
  check: async () => {
    const { data } = await apiClient.get('/health');
    return data;
  },
  ready: async () => {
    const { data } = await apiClient.get('/health/ready');
    return data;
  },
};
