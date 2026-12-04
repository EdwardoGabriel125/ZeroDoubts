import { ProcessingProgressCard } from "../../components/ProcessingProgressCard";
import {
  documentStatusLabel,
  formatDateTime,
  formatNumber,
  formatPercent,
  formatScore,
  toneLabel,
} from "../../utils/format";
import { usePanel } from "./hooks/usePanel";

const actionTypeLabel: Record<string, string> = {
  documentacao: "Documentação",
  glossario: "Glossário",
  rag: "RAG",
};

const ragStatusLabel: Record<string, string> = {
  idle: "Ocioso",
  processando: "Processando",
  concluido: "Concluído",
  falhou: "Falhou",
};

export function PanelPage() {
  const panel = usePanel();

  if (panel.loading && !panel.panel) {
    return <p className="muted page-loading">Carregando painel...</p>;
  }

  if (!panel.panel) {
    return <p className="error-text">{panel.error || "Não foi possível carregar o painel."}</p>;
  }

  return (
    <div className="stack">
      {panel.error && <p className="error-text">{panel.error}</p>}
      {panel.notice && <p className="success-text">{panel.notice}</p>}

      <ProcessingProgressCard processing={panel.panel.processing} />

      <div className="panel-toolbar">
        <div>
          <h3>Painel de eficácia</h3>
          <p className="muted small">
            {panel.isOwner
              ? "Você é o dono: pode editar configurações e reprocessar o RAG."
              : "Você é gerente: acesso somente leitura."}
          </p>
        </div>
        <div className="button-row">
          <button type="button" className="secondary-button" onClick={() => void panel.loadPanel()}>
            Atualizar
          </button>
          {panel.isOwner && (
            <button
              type="button"
              className="secondary-button"
              disabled={panel.loadingSuggestions}
              onClick={() => void panel.handleSuggestions()}
            >
              {panel.loadingSuggestions ? "Gerando..." : "Gerar sugestões com IA"}
            </button>
          )}
        </div>
      </div>

      <section className="metric-grid">
        <article className="card metric-card">
          <span className="metric-label">Precisão do RAG</span>
          <strong className="metric-value">{formatPercent(panel.panel.metrics.rag_accuracy)}</strong>
        </article>
        <article className="card metric-card">
          <span className="metric-label">Taxa de resposta</span>
          <strong className="metric-value">{formatPercent(panel.panel.metrics.answer_rate)}</strong>
        </article>
        <article className="card metric-card">
          <span className="metric-label">Nota média</span>
          <strong className="metric-value">{formatScore(panel.panel.metrics.average_rating)} / 5</strong>
        </article>
        <article className="card metric-card">
          <span className="metric-label">Score de avaliação</span>
          <strong className="metric-value">{formatPercent(panel.panel.metrics.evaluation_score)}</strong>
        </article>
        <article className="card metric-card">
          <span className="metric-label">Perguntas</span>
          <strong className="metric-value">{formatNumber(panel.panel.metrics.total_questions)}</strong>
          <small>
            {formatNumber(panel.panel.metrics.answered_questions)} respondidas ·{" "}
            {formatNumber(panel.panel.metrics.unanswered_questions)} sem resposta
          </small>
        </article>
        <article className="card metric-card">
          <span className="metric-label">Avaliações</span>
          <strong className="metric-value">{formatNumber(panel.panel.metrics.total_evaluations)}</strong>
        </article>
        <article className="card metric-card">
          <span className="metric-label">Status do RAG</span>
          <strong className="metric-value">
            {ragStatusLabel[panel.panel.metrics.rag_rebuild_status] ?? panel.panel.metrics.rag_rebuild_status}
          </strong>
          <small>Último rebuild: {formatDateTime(panel.panel.metrics.last_rebuilt_at)}</small>
        </article>
        <article className="card metric-card">
          <span className="metric-label">Documento</span>
          <strong className="metric-value">{documentStatusLabel[panel.doc.status] ?? panel.doc.status}</strong>
          <small>{panel.doc.title}</small>
        </article>
      </section>

      {panel.isOwner && (
        <section className="card">
          <h3>Reprocessar RAG</h3>
          <p className="muted small">
            Reprocessa o PDF e recria os chunks. Marque a opção para aplicar o glossário durante a extração.
          </p>
          <div className="inline-controls">
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={panel.applyGlossary}
                onChange={(event) => panel.setApplyGlossary(event.target.checked)}
              />
              Aplicar glossário
            </label>
            <button
              type="button"
              className="primary-button"
              disabled={panel.rebuilding}
              onClick={() => void panel.handleRebuild()}
            >
              {panel.rebuilding ? "Iniciando..." : "Reprocessar"}
            </button>
          </div>
        </section>
      )}

      <section className="card">
        <h3>Perguntas frequentes</h3>
        {panel.panel.frequent_questions.length === 0 ? (
          <p className="muted">Ainda não há perguntas registradas.</p>
        ) : (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Pergunta</th>
                  <th>Tipo</th>
                  <th>Ocorrências</th>
                  <th>Respondidas</th>
                  <th>Última vez</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {panel.panel.frequent_questions.map((question) => (
                  <tr key={question.id}>
                    <td>{question.question}</td>
                    <td>{question.question_type}</td>
                    <td>{formatNumber(question.occurrences)}</td>
                    <td>{formatNumber(question.answered_count)}</td>
                    <td>{formatDateTime(question.last_asked_at)}</td>
                    <td>
                      <button
                        type="button"
                        className="link-button"
                        disabled={panel.loadingQuestion}
                        onClick={() => void panel.handleInvestigate(question.id)}
                      >
                        Investigar
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {panel.questionDetail && (
          <div className="investigation">
            <div className="investigation-header">
              <h4>Investigação: {panel.questionDetail.question.question}</h4>
              <button type="button" className="link-button" onClick={() => panel.setQuestionDetail(null)}>
                fechar
              </button>
            </div>

            {panel.questionDetail.conversations.length === 0 ? (
              <p className="muted small">Nenhuma conversa encontrada para esta pergunta.</p>
            ) : (
              panel.questionDetail.conversations.map((conversation) => (
                <article key={conversation.chat_id} className="investigation-chat">
                  <small>{formatDateTime(conversation.created_at)}</small>
                  {conversation.messages.map((message) => (
                    <p key={message.id} className={`investigation-message ${message.role}`}>
                      <strong>{message.role === "user" ? "Pergunta" : "Resposta"}:</strong> {message.content}
                    </p>
                  ))}
                </article>
              ))
            )}
          </div>
        )}
      </section>

      <section className="card">
        <h3>Avaliações</h3>
        {panel.panel.evaluations.length === 0 ? (
          <p className="muted">Ainda não há avaliações.</p>
        ) : (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Pergunta</th>
                  <th>Resposta da IA</th>
                  <th>Nota</th>
                  <th>Encontrou resposta?</th>
                  <th>Comentário</th>
                  <th>Data</th>
                  {panel.isOwner && <th>Usuário</th>}
                </tr>
              </thead>
              <tbody>
                {panel.panel.evaluations.map((evaluation) => (
                  <tr key={evaluation.id}>
                    <td>{evaluation.question || "—"}</td>
                    <td>{evaluation.answer || "—"}</td>
                    <td>{evaluation.rating} / 5</td>
                    <td>{evaluation.found_answer === null ? "—" : evaluation.found_answer ? "Sim" : "Não"}</td>
                    <td>{evaluation.comment || "—"}</td>
                    <td>{formatDateTime(evaluation.created_at)}</td>
                    {panel.isOwner && <td>{evaluation.user_name ?? "—"}</td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="card">
        <h3>Contexto da IA</h3>
        <dl className="detail-list">
          <div>
            <dt>Tom</dt>
            <dd>{toneLabel[panel.tone]}</dd>
          </div>
          <div>
            <dt>Contexto do negócio</dt>
            <dd>{panel.businessContext || "Não informado."}</dd>
          </div>
          <div>
            <dt>Prompt personalizado</dt>
            <dd>{panel.customTone || "Não informado."}</dd>
          </div>
        </dl>

        {panel.isOwner ? (
          <form className="form-grid" onSubmit={panel.handleSaveConfig}>
            <label>
              Tom da IA
              <select value={panel.tone} onChange={(event) => panel.setTone(event.target.value as typeof panel.tone)}>
                <option value="formal">Formal</option>
                <option value="coloquial">Coloquial</option>
                <option value="meio_termo">Meio termo</option>
                <option value="personalizado">Personalizado</option>
              </select>
            </label>

            <label>
              Prompt do tom personalizado
              <textarea
                value={panel.customTone}
                rows={3}
                maxLength={1000}
                placeholder="Ex.: use linguagem simples e explique siglas."
                onChange={(event) => panel.setCustomTone(event.target.value)}
              />
            </label>

            <label>
              Contexto do negócio
              <textarea
                value={panel.businessContext}
                rows={4}
                maxLength={2000}
                placeholder="Descreva a organização, o público e o que a IA deve considerar."
                onChange={(event) => panel.setBusinessContext(event.target.value)}
              />
            </label>

            <button type="submit" className="primary-button" disabled={panel.savingConfig}>
              {panel.savingConfig ? "Salvando..." : "Salvar configuração"}
            </button>
          </form>
        ) : (
          <p className="muted small">Somente o dono do documento pode alterar o contexto da IA.</p>
        )}
      </section>

      <section className="card">
        <h3>Glossário</h3>
        {panel.panel.glossary.length === 0 ? (
          <p className="muted">Nenhum termo cadastrado.</p>
        ) : (
          <dl className="detail-list">
            {panel.panel.glossary.map((glossaryTerm) => (
              <div key={glossaryTerm.id}>
                <dt>{glossaryTerm.term}</dt>
                <dd>{glossaryTerm.definition || "Sem definição."}</dd>
              </div>
            ))}
          </dl>
        )}

        {panel.isOwner && (
          <form className="form-grid" onSubmit={panel.handleAddGlossary}>
            <label>
              Termo
              <input
                value={panel.term}
                required
                maxLength={200}
                placeholder="Ex.: segunda via"
                onChange={(event) => panel.setTerm(event.target.value)}
              />
            </label>
            <label>
              Definição
              <input
                value={panel.definition}
                maxLength={500}
                placeholder="Ex.: emissão de segundo exemplar"
                onChange={(event) => panel.setDefinition(event.target.value)}
              />
            </label>
            <button type="submit" className="primary-button" disabled={panel.savingGlossary}>
              {panel.savingGlossary ? "Adicionando..." : "Adicionar termo"}
            </button>
          </form>
        )}
      </section>

      {panel.suggestions && (
        <section className="card">
          <h3>Sugestões da IA</h3>
          <p>{panel.suggestions.resumo}</p>
          <div className="suggestion-list">
            {panel.suggestions.sugestoes.map((suggestion, index) => (
              <article key={`${suggestion.titulo}-${index}`} className="suggestion-item">
                <div className="suggestion-header">
                  <strong>{suggestion.titulo}</strong>
                  <span className={`badge priority-${suggestion.prioridade}`}>{suggestion.prioridade}</span>
                </div>
                <p>{suggestion.descricao}</p>
                <small>Tipo: {actionTypeLabel[suggestion.tipo] ?? suggestion.tipo}</small>
              </article>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
