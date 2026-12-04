export interface User {
  id: string;
  name: string;
  email: string;
}

export interface Session {
  token: string;
  user: User;
}

export type DocumentStatus = "processando" | "concluido" | "falhou";
export type ExtractionQuality = "boa" | "parcial" | "baixa" | "pendente" | "falhou";
export type PermissionType = "only_chosen";
export type AccessType = "owner" | "gerente" | "visualizador" | "public";

export type ProcessingStage =
  | "iniciando"
  | "extraindo"
  | "dividindo"
  | "gerando_embeddings"
  | "salvando"
  | "concluido"
  | "falhou";

export interface ProcessingProgress {
  status: DocumentStatus;
  stage: ProcessingStage;
  message: string | null;
  progress_percent: number;
  processed_pages: number;
  total_pages: number;
  processed_chunks: number;
  total_chunks: number;
  ocr_pages: number;
  is_rebuild: boolean;
  started_at: string | null;
  updated_at: string | null;
  finished_at: string | null;
}

export interface DocumentLimits {
  max_pdf_size_mb: number;
  max_pdf_pages: number;
}

/**
 * Documento como ele volta de /document/all, /document/shared e /document/{id}.
 * Campos de código/permissões só existem para o owner.
 */
export interface OwnerDocument {
  id: string;
  title: string;
  status: DocumentStatus;
  description: string;
  error_message?: string | null;
  admin_code?: number;
  view_code?: number;
  permission_type?: PermissionType;
  admin_permission_users?: string[];
  view_permission_users?: string[];
  is_owner?: boolean;
  access_type?: AccessType;
}

export interface UploadResponse {
  document_id: string;
  filename: string;
  status: DocumentStatus;
  admin_code: number;
  view_code: number;
}

export interface DocumentUpdateResponse {
  message: string;
  title: string;
  status: DocumentStatus;
  description: string;
  error_message?: string | null;
  admin_code: number;
  view_code: number;
  permissao_visualizacao_tipo: PermissionType;
  permissao_admin_users: string[];
  permissao_visualizacao_users: string[];
}

export interface ExtractionStatus {
  document_id: string;
  status: DocumentStatus;
  extraction_quality: ExtractionQuality;
  page_coverage: number;
  pages_with_text: number;
  total_pages: number;
  chunks_count: number;
  total_characters: number;
  average_characters_per_page: number;
  processing?: ProcessingProgress | null;
  error_message?: string | null;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  page_from_doc: number[] | null;
  answered: boolean | null;
  created_at: string;
  pending?: boolean;
}

export interface Conversation {
  chat_id: string;
  document_id: string;
  title: string | null;
  created_at: string;
  messages: ChatMessage[];
}

export interface ChatsResponse {
  message: string;
  chats: Conversation[];
}

export interface ChatResponse {
  message: string;
  chat: Conversation;
}

export interface ChatAnswer {
  chat_id: string;
  message_id: string;
  pages: number[];
  response: string;
  answered: boolean;
}

export interface Evaluation {
  id: string;
  conversation_id?: string;
  message_id?: string;
  user_id?: string;
  user_name?: string | null;
  question?: string | null;
  answer?: string | null;
  rating: number;
  comment: string | null;
  found_answer: boolean | null;
  created_at: string;
}

export interface EvaluationResponse {
  message: string;
  evaluation: Evaluation;
}

export interface PanelMetrics {
  rag_accuracy: number;
  answer_rate: number;
  average_rating: number;
  evaluation_score: number;
  total_questions: number;
  answered_questions: number;
  unanswered_questions: number;
  total_evaluations: number;
  rag_rebuild_status: string;
  last_rebuilt_at: string | null;
}

export interface FrequentQuestion {
  id: string;
  question: string;
  question_type: string;
  occurrences: number;
  answered_count: number;
  last_asked_at: string | null;
}

export interface GlossaryTerm {
  id: string;
  term: string;
  definition: string | null;
  created_at: string;
}

export interface PanelData {
  access_type: AccessType;
  document: {
    id: string;
    title: string;
    status: DocumentStatus;
    description: string;
  };
  metrics: PanelMetrics;
  processing: ProcessingProgress | null;
  frequent_questions: FrequentQuestion[];
  evaluations: Evaluation[];
  glossary: GlossaryTerm[];
}

export interface PanelQuestionDetail {
  question: FrequentQuestion;
  conversations: Conversation[];
}

export type AITone = "formal" | "coloquial" | "meio_termo" | "personalizado";

export interface AIConfig {
  tone: AITone;
  custom_tone_prompt: string | null;
  business_context: string | null;
  updated_at?: string | null;
}

export interface AIConfigResponse {
  access_type: AccessType;
  config: AIConfig;
  glossary: GlossaryTerm[];
}

export interface AIConfigSaveResponse {
  message: string;
  config: AIConfig;
}

export interface PanelSuggestionItem {
  titulo: string;
  descricao: string;
  tipo: "documentacao" | "glossario" | "rag";
  prioridade: "alta" | "media" | "baixa";
}

export interface PanelSuggestions {
  resumo: string;
  sugestoes: PanelSuggestionItem[];
}

export interface GlossaryCreateResponse {
  message: string;
  glossary: GlossaryTerm;
}

export interface RebuildResponse {
  message: string;
  status: string;
  apply_glossary: boolean;
}
