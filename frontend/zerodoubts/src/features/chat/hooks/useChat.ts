import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useNavigate, useParams } from "react-router";

import { getApiErrorMessage } from "../../../services/api";
import type { ChatMessage, Conversation } from "../../../types";
import { useDocumentContext } from "../../documents/hooks/useDocumentContext";
import { askQuestion, buildLocalMessage, getChat, listChats } from "../api/api";

export function useChat() {
  const { doc } = useDocumentContext();
  const { chatId } = useParams<{ chatId?: string }>();
  const navigate = useNavigate();

  const [chats, setChats] = useState<Conversation[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loadedChatId, setLoadedChatId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [retryableError, setRetryableError] = useState(false);

  const canEvaluate = doc.access_type !== "owner" && doc.access_type !== "gerente";
  const canAsk = doc.status === "concluido";

  const refreshChats = useCallback(async () => {
    try {
      const all = await listChats();
      setChats(all.filter((conversation) => conversation.document_id === doc.id));
    } catch (err) {
      setRetryableError(false);
      setError(getApiErrorMessage(err));
    }
  }, [doc.id]);

  useEffect(() => {
    let active = true;

    (async () => {
      try {
        const all = await listChats();
        if (!active) return;
        setChats(all.filter((conversation) => conversation.document_id === doc.id));
      } catch (err) {
        if (active) {
          setRetryableError(false);
          setError(getApiErrorMessage(err));
        }
      }
    })();

    return () => {
      active = false;
    };
  }, [doc.id]);

  useEffect(() => {
    if (!chatId) return;

    let active = true;

    getChat(chatId)
      .then((conversation) => {
        if (!active) return;
        setMessages(conversation.messages);
        setLoadedChatId(chatId);
      })
      .catch((err) => {
        if (!active) return;
        setMessages([]);
        setLoadedChatId(chatId);
        setRetryableError(false);
        setError(getApiErrorMessage(err));
      });

    return () => {
      active = false;
    };
  }, [chatId]);

  const visibleMessages = chatId && loadedChatId === chatId ? messages : [];
  const loadingChat = Boolean(chatId) && loadedChatId !== chatId;

  const sendMessage = async (rawContent: string) => {
    const content = rawContent.trim();
    if (!content || sending) return;

    if (!canAsk) {
      setRetryableError(false);
      setError("O documento ainda não terminou o processamento.");
      return;
    }

    setSending(true);
    setRetryableError(false);
    setError("");

    try {
      const answer = await askQuestion(doc.id, content, chatId);
      const userMessage = buildLocalMessage("user", content, { pending: false });
      const assistantMessage = buildLocalMessage("assistant", answer.response, {
        id: answer.message_id,
        page_from_doc: answer.pages,
        answered: answer.answered,
        pending: false,
      });

      if (chatId) {
        setMessages((current) => [...current, userMessage, assistantMessage]);
      } else {
        setMessages([userMessage, assistantMessage]);
        setLoadedChatId(answer.chat_id);
        navigate(`/documents/${doc.id}/chat/${answer.chat_id}`, { replace: true });
      }

      setInput("");
      void refreshChats();
    } catch (err) {
      setRetryableError(true);
      setError(getApiErrorMessage(err));
    } finally {
      setSending(false);
    }
  };

  const handleSend = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void sendMessage(input);
  };

  const retryLastMessage = () => {
    if (!input.trim() || sending) return;
    void sendMessage(input);
  };

  const startNewChat = () => {
    setMessages([]);
    setError("");
    setRetryableError(false);
    navigate(`/documents/${doc.id}/chat`);
  };

  const selectChat = (conversation: Conversation) => {
    navigate(`/documents/${doc.id}/chat/${conversation.chat_id}`);
  };

  return {
    doc,
    chatId,
    chats,
    messages: visibleMessages,
    input,
    setInput,
    loadingChat,
    sending,
    error,
    canEvaluate,
    canAsk,
    canRetry: Boolean(retryableError && input.trim() && !sending),
    handleSend,
    retryLastMessage,
    startNewChat,
    selectChat,
  };
}
