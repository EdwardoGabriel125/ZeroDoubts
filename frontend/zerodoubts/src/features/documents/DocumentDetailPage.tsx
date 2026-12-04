import { Link } from "react-router";

import { ProcessingProgressCard } from "../../components/ProcessingProgressCard";

import {
  accessTypeLabel,
  documentStatusLabel,
  extractionQualityLabel,
  formatNumber,
  formatPercent,
  permissionTypeLabel,
} from "../../utils/format";
import { useDocumentDetail } from "./hooks/useDocumentDetail";

export function DocumentDetailPage() {
  const detail = useDocumentDetail();
  const { doc, status } = detail;

  return (
    <div className="stack">
      {detail.error && <p className="error-text">{detail.error}</p>}
      {detail.notice && <p className="success-text">{detail.notice}</p>}

      <ProcessingProgressCard processing={detail.status?.processing} />

      <div className="detail-grid">
        <section className="card">
          <h3>Resumo</h3>
          <dl className="detail-list">
            <div>
              <dt>Status</dt>
              <dd>
                <span className={`badge ${doc.status}`}>{documentStatusLabel[doc.status] ?? doc.status}</span>
              </dd>
            </div>
            <div>
              <dt>Seu acesso</dt>
              <dd>{doc.access_type ? accessTypeLabel[doc.access_type] : "—"}</dd>
            </div>
            <div>
              <dt>Visibilidade</dt>
              <dd>{doc.permission_type ? permissionTypeLabel[doc.permission_type] : "—"}</dd>
            </div>
          </dl>

          {detail.isOwner && doc.error_message && (
            <p className="error-text small">Erro no processamento: {doc.error_message}</p>
          )}

          <div className="button-row">
            <Link className="secondary-button" to={`/documents/${doc.id}/chat`}>
              Abrir chat
            </Link>
            {detail.canAccessPanel && (
              <Link className="secondary-button" to={`/documents/${doc.id}/panel`}>
                Abrir painel
              </Link>
            )}
          </div>
        </section>

        {detail.canAccessPanel && (
          <section className="card">
            <h3>Extração / OCR</h3>
            {detail.loadingStatus ? (
              <p className="muted">Carregando status...</p>
            ) : status ? (
              <>
                <dl className="detail-list">
                  <div>
                    <dt>Qualidade</dt>
                    <dd>
                      <span className={`badge quality-${status.extraction_quality}`}>
                        {extractionQualityLabel[status.extraction_quality]}
                      </span>
                    </dd>
                  </div>
                  <div>
                    <dt>Cobertura de páginas</dt>
                    <dd>{formatPercent(status.page_coverage)}</dd>
                  </div>
                  <div>
                    <dt>Páginas com texto</dt>
                    <dd>
                      {formatNumber(status.pages_with_text)} / {formatNumber(status.total_pages)}
                    </dd>
                  </div>
                  <div>
                    <dt>Chunks gerados</dt>
                    <dd>{formatNumber(status.chunks_count)}</dd>
                  </div>
                  <div>
                    <dt>Total de caracteres</dt>
                    <dd>{formatNumber(status.total_characters)}</dd>
                  </div>
                  <div>
                    <dt>Média por página</dt>
                    <dd>{formatNumber(status.average_characters_per_page)}</dd>
                  </div>
                </dl>

                {status.status === "processando" && (
                  <p className="muted small">Processando em segundo plano. Esta tela atualiza sozinha.</p>
                )}
              </>
            ) : (
              <p className="muted">Sem dados de extração.</p>
            )}
          </section>
        )}
      </div>

      {detail.isOwner && (
        <section className="card">
          <h3>Códigos de acesso</h3>
          <p className="muted small">
            Compartilhe o código de gerente para dar leitura ao painel e o de visualização para liberar apenas o chat.
          </p>
          <div className="code-grid">
            <div className="code-box">
              <span>Gerente</span>
              <code>{doc.admin_code ?? "—"}</code>
              <button type="button" className="link-button" onClick={() => void detail.copyCode(doc.admin_code)}>
                copiar
              </button>
            </div>
            <div className="code-box">
              <span>Visualização</span>
              <code>{doc.view_code ?? "—"}</code>
              <button type="button" className="link-button" onClick={() => void detail.copyCode(doc.view_code)}>
                copiar
              </button>
            </div>
          </div>
        </section>
      )}

      {detail.isOwner && (
        <section className="card">
          <h3>Editar documento</h3>
          <form className="form-grid" onSubmit={detail.handleSave}>
            <label>
              Título
              <input
                value={detail.title}
                required
                maxLength={200}
                onChange={(event) => detail.setTitle(event.target.value)}
              />
            </label>

            <label>
              Descrição
              <input
                value={detail.description}
                required
                maxLength={500}
                onChange={(event) => detail.setDescription(event.target.value)}
              />
            </label>

            <label>
              IDs de gerentes (UUIDs separados por vírgula)
              <input value={detail.adminUsers} onChange={(event) => detail.setAdminUsers(event.target.value)} />
            </label>

            <label>
              IDs de visualizadores (UUIDs separados por vírgula)
              <input value={detail.viewUsers} onChange={(event) => detail.setViewUsers(event.target.value)} />
            </label>

            <div className="button-row">
              <button type="submit" className="primary-button" disabled={detail.saving}>
                {detail.saving ? "Salvando..." : "Salvar alterações"}
              </button>
              <button
                type="button"
                className="danger-button"
                disabled={detail.deleting}
                onClick={() => void detail.handleDelete()}
              >
                {detail.deleting ? "Excluindo..." : "Excluir documento"}
              </button>
            </div>
          </form>
        </section>
      )}
    </div>
  );
}
