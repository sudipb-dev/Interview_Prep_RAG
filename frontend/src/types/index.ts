// Document types
export type ProcessingStatus = 
  | 'uploaded' 
  | 'queued' 
  | 'processing' 
  | 'embedding' 
  | 'indexed' 
  | 'failed' 
  | 'deleted';

export interface DocumentSummary {
  id: string;
  filename: string;
  file_type: string;
  file_size: number;
  processing_status: ProcessingStatus;
  total_chunks: number;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentDetail extends DocumentSummary {
  storage_path: string;
  file_hash: string;
  version: number;
}

export interface ChunkSummary {
  chunk_index: number;
  page_number: number | null;
  section_name: string | null;
  content_preview: string;
}

// Citation types
export interface Citation {
  document_name: string;
  page_number: number | null;
  section_name: string | null;
  excerpt: string;
  relevance_score: number;
}

// Chat types
export type AnswerMode = 'quick' | 'detailed' | 'deep_dive' | 'interview' | 'code';

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  answer_mode?: AnswerMode;
  citations?: Citation[];
  created_at: string;
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
  answer_mode: AnswerMode;
  conversation_id: string;
  abstained: boolean;
  token_usage?: {
    prompt_tokens: number;
    completion_tokens: number;
  };
}

// Conversation types
export interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail extends Conversation {
  messages: Message[];
}

// API response types
export interface PagedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface KnowledgeBaseStats {
  total_documents: number;
  indexed_documents: number;
  failed_documents: number;
  total_chunks: number;
  collection_name: string;
  qdrant_points: number;
}

export interface ApiError {
  error_code: string;
  message: string;
  request_id: string;
}
