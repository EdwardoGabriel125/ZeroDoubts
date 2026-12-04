import api from "../../../services/api";
import type {
  ChatAnswer,
  ChatMessage,
  ChatResponse,
  ChatsResponse,
  Conversation,
  EvaluationResponse,
} from "../../../types";

export async function listChats(): Promise<Conversation[]> {
  const response = await api.get("/chat/all", { skipGlobalErrorHandler: true });
  const data = response.data as ChatsResponse;
  return data.chats ?? [];
}

export async function getChat(chatId: string): Promise<Conversation> {
  const response = await api.get(`/chat/${chatId}`, { skipGlobalErrorHandler: true });
  const data = response.data as ChatResponse;
  return data.chat;
}

export async function askQuestion(docId: string, content: string, chatId?: string): Promise<ChatAnswer> {
  const path = chatId ? `/chat/${docId}/${chatId}` : `/chat/${docId}`;
  const response = await api.post(
    path,
    { user_content: content },
    { skipGlobalErrorHandler: true },
  );
  return response.data as ChatAnswer;
}

export async function evaluateMessage(
  messageId: string,
  payload: { rating: number; comment?: string; found_answer?: boolean },
): Promise<EvaluationResponse> {
  const response = await api.post(
    `/evaluation/${messageId}`,
    payload,
    { skipGlobalErrorHandler: true },
  );
  return response.data as EvaluationResponse;
}

export function buildLocalMessage(
  role: ChatMessage["role"],
  content: string,
  extra: Partial<ChatMessage> = {},
): ChatMessage {
  return {
    id: `local-${Date.now()}-${Math.random().toString(16).slice(2)}`,
    role,
    content,
    page_from_doc: null,
    answered: null,
    created_at: new Date().toISOString(),
    pending: true,
    ...extra,
  };
}
