import { useEffect, useRef } from "react";

import { formatDateTime } from "../../utils/format";
import { EvaluationForm } from "./components/EvaluationForm";
import { useChat } from "./hooks/useChat";

export function ChatPage() {
  const chat = useChat();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chat.messages.length, chat.sending]);

  return (
    <div className="stack">
      {!chat.canAsk && (
        <p className="callout">
          O documento está com status <strong>{chat.doc.status}</strong>. O chat libera quando o processamento
          terminar.
        </p>
      )}

      {chat.error && (
        <div className="callout">
          <p className="error-text">{chat.error}</p>
          {chat.canRetry && (
            <button type="button" className="secondary-button small" onClick={chat.retryLastMessage}>
              Tentar novamente
            </button>
          )}
        </div>
      )}

      <div className="chat-layout">
        <aside className="card chat-sidebar">
          <div className="chat-sidebar-header">
            <h3>Conversas</h3>
            <button type="button" className="secondary-button small" onClick={chat.startNewChat}>
              Nova
            </button>
          </div>

          {chat.chats.length === 0 ? (
            <p className="muted small">Nenhuma conversa ainda.</p>
          ) : (
            <ul className="chat-list">
              {chat.chats.map((conversation) => (
                <li key={conversation.chat_id}>
                  <button
                    type="button"
                    className={conversation.chat_id === chat.chatId ? "chat-list-item active" : "chat-list-item"}
                    onClick={() => chat.selectChat(conversation)}
                  >
                    <strong>{conversation.title || "Conversa sem título"}</strong>
                    <small>{formatDateTime(conversation.created_at)}</small>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </aside>

        <section className="card chat-main">
          <div className="chat-messages">
            {chat.loadingChat ? (
              <p className="muted">Carregando conversa...</p>
            ) : chat.messages.length === 0 ? (
              <div className="chat-empty">
                <h3>Pergunte ao documento</h3>
                <p className="muted">
                  As respostas usam apenas o conteúdo do PDF. Se a informação não estiver lá, a IA avisa.
                </p>
              </div>
            ) : (
              chat.messages.map((message) => (
                <article key={message.id} className={`message ${message.role}`}>
                  <div className="message-meta">
                    <strong>{message.role === "user" ? "Você" : "ZeroDoubts"}</strong>
                    <small>{formatDateTime(message.created_at)}</small>
                  </div>

                  <p className="message-content">{message.content}</p>

                  {message.role === "assistant" && (
                    <div className="message-footer">
                      {message.page_from_doc && message.page_from_doc.length > 0 && (
                        <small>Páginas citadas: {message.page_from_doc.join(", ")}</small>
                      )}
                      {message.answered === false && <span className="badge warning">Sem resposta no documento</span>}
                    </div>
                  )}

                  {message.role === "assistant" && chat.canEvaluate && !message.id.startsWith("local-") && (
                    <EvaluationForm messageId={message.id} />
                  )}
                </article>
              ))
            )}
            {chat.sending && <p className="muted small">A IA está respondendo...</p>}
            <div ref={messagesEndRef} />
          </div>

          <form className="chat-input" onSubmit={chat.handleSend}>
            <textarea
              value={chat.input}
              rows={2}
              maxLength={500}
              required
              disabled={!chat.canAsk || chat.sending || chat.loadingChat}
              placeholder={chat.canAsk ? "Digite sua pergunta sobre o documento..." : "Aguardando o processamento do documento"}
              onChange={(event) => chat.setInput(event.target.value)}
            />
            <button
              type="submit"
              className="primary-button"
              disabled={!chat.canAsk || chat.sending || chat.loadingChat || !chat.input.trim()}
            >
              {chat.sending ? "Enviando..." : "Perguntar"}
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
