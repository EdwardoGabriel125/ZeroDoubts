import { Link } from "react-router";

import { documentStatusLabel, permissionTypeLabel } from "../../utils/format";
import { useDocuments } from "./hooks/useDocuments";

const DocumentsPage = () => {
  const documents = useDocuments();

  return (
    <section className="page">
      <header className="page-header">
        <div>
          <h2>Meus documentos</h2>
          <p>Envie PDFs, acompanhe a extração e compartilhe por código.</p>
        </div>
        <div className="button-row">
          <button type="button" className="secondary-button" onClick={() => void documents.loadDocuments()}>
            Atualizar
          </button>
          <button
            type="button"
            className="primary-button"
            onClick={() => documents.setShowUpload((value) => !value)}
          >
            {documents.showUpload ? "Fechar envio" : "Enviar PDF"}
          </button>
        </div>
      </header>

      {documents.error && <p className="error-text">{documents.error}</p>}
      {documents.notice && <p className="success-text">{documents.notice}</p>}

      {documents.createdCodes && (
        <div className="callout">
          <strong>Guarde os códigos de acesso:</strong>
          <span>
            Gerente: <code>{documents.createdCodes.admin}</code>{" "}
            <button
              type="button"
              className="link-button"
              onClick={() => void documents.copyCode(documents.createdCodes!.admin)}
            >
              copiar
            </button>
          </span>
          <span>
            Visualização: <code>{documents.createdCodes.view}</code>{" "}
            <button
              type="button"
              className="link-button"
              onClick={() => void documents.copyCode(documents.createdCodes!.view)}
            >
              copiar
            </button>
          </span>
          <Link className="link-button" to={`/documents/${documents.createdCodes.id}`}>
            Abrir documento
          </Link>
        </div>
      )}

      {documents.showUpload && (
        <form className="card form-grid" onSubmit={documents.handleUpload}>
          <h3>Novo documento</h3>

          <label>
            Título
            <input
              value={documents.title}
              maxLength={200}
              placeholder="Ex.: Política de férias"
              onChange={(event) => documents.setTitle(event.target.value)}
            />
          </label>

          <label>
            Descrição
            <input
              value={documents.description}
              maxLength={500}
              required
              placeholder="Resumo do conteúdo do PDF"
              onChange={(event) => documents.setDescription(event.target.value)}
            />
          </label>

          <label>
            Arquivo PDF
            <input type="file" accept="application/pdf,.pdf" required onChange={documents.handleFileChange} />
            <span className="muted small">
              Limite: até {documents.limits ? `${documents.limits.max_pdf_size_mb} MB` : "20 MB"} e{" "}
              {documents.limits?.max_pdf_pages ?? 300} páginas.
            </span>
          </label>

          <label>
            IDs de gerentes (UUIDs separados por vírgula)
            <input
              value={documents.adminUsers}
              placeholder="opcional"
              onChange={(event) => documents.setAdminUsers(event.target.value)}
            />
          </label>

          <label>
            IDs de visualizadores (UUIDs separados por vírgula)
            <input
              value={documents.viewUsers}
              placeholder="opcional"
              onChange={(event) => documents.setViewUsers(event.target.value)}
            />
          </label>

          <p className="muted small">
            Os IDs são os mesmos exibidos na conta do usuário. Você pode convidar as pessoas depois usando os
            códigos de acesso.
          </p>

          <button type="submit" className="primary-button" disabled={documents.uploading}>
            {documents.uploading ? "Enviando..." : "Enviar documento"}
          </button>
        </form>
      )}

      <form className="card inline-form" onSubmit={documents.handleJoin}>
        <div>
          <h3>Entrar em um documento</h3>
          <p>Recebeu um código de acesso? Informe abaixo.</p>
        </div>
        <div className="inline-controls">
          <input
            value={documents.joinCode}
            inputMode="numeric"
            pattern="[0-9]{8}"
            maxLength={8}
            required
            placeholder="8 dígitos"
            onChange={(event) => documents.setJoinCode(event.target.value.replace(/\D/g, ""))}
          />
          <button
            type="submit"
            className="secondary-button"
            disabled={documents.joining || documents.joinCode.length !== 8}
          >
            {documents.joining ? "Entrando..." : "Entrar"}
          </button>
        </div>
      </form>

      <div className="filters card">
        <label>
          Buscar
          <input
            value={documents.search}
            placeholder="Título ou descrição"
            onChange={(event) => documents.setSearch(event.target.value)}
          />
        </label>
        <label>
          Status
          <select
            value={documents.statusFilter}
            onChange={(event) => documents.setStatusFilter(event.target.value as typeof documents.statusFilter)}
          >
            <option value="todos">Todos</option>
            <option value="processando">Processando</option>
            <option value="concluido">Pronto</option>
            <option value="falhou">Falhou</option>
          </select>
        </label>
        <label>
          Vínculo nos compartilhados
          <select
            value={documents.relationFilter}
            onChange={(event) => documents.setRelationFilter(event.target.value as typeof documents.relationFilter)}
          >
            <option value="todos">Todos</option>
            <option value="gerente">Gerente</option>
            <option value="visualizador">Visualizador</option>
          </select>
        </label>
      </div>

      {documents.loading ? (
        <p className="muted page-loading">Carregando documentos...</p>
      ) : (
        <>
          <h3 className="section-title">Documentos que eu criei</h3>
          {documents.filteredMine.length === 0 ? (
            <p className="muted">Nenhum documento encontrado.</p>
          ) : (
            <div className="document-grid">
              {documents.filteredMine.map((doc) => (
                <Link key={doc.id} to={`/documents/${doc.id}`} className="card document-card">
                  <div className="document-card-top">
                    <h4>{doc.title}</h4>
                    <span className={`badge ${doc.status}`}>{documentStatusLabel[doc.status] ?? doc.status}</span>
                  </div>
                  <p>{doc.description}</p>
                  <div className="document-card-meta">
                    <small>Gerente: {doc.admin_code ?? "—"}</small>
                    <small>Visualização: {doc.view_code ?? "—"}</small>
                    {doc.permission_type && <small>{permissionTypeLabel[doc.permission_type]}</small>}
                  </div>
                  {doc.error_message && <p className="error-text small">{doc.error_message}</p>}
                </Link>
              ))}
            </div>
          )}

          <h3 className="section-title">Compartilhados comigo</h3>
          {documents.filteredShared.length === 0 ? (
            <p className="muted">Nenhum documento compartilhado encontrado.</p>
          ) : (
            <div className="document-grid">
              {documents.filteredShared.map((doc) => (
                <Link key={doc.id} to={`/documents/${doc.id}`} className="card document-card">
                  <div className="document-card-top">
                    <h4>{doc.title}</h4>
                    <span className={`badge ${doc.status}`}>{documentStatusLabel[doc.status] ?? doc.status}</span>
                  </div>
                  <p>{doc.description}</p>
                  <div className="document-card-meta">
                    <small>{doc.access_type === "gerente" ? "Você é gerente" : "Você pode visualizar"}</small>
                    {doc.permission_type && <small>{permissionTypeLabel[doc.permission_type]}</small>}
                  </div>
                </Link>
              ))}
            </div>
          )}
        </>
      )}
    </section>
  );
};

export default DocumentsPage;
