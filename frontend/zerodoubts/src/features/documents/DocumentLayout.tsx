import { Link, NavLink, Outlet } from "react-router";

import { accessTypeLabel, documentStatusLabel } from "../../utils/format";
import type { DocumentOutletContext } from "./hooks/useDocumentContext";
import { useDocumentLayout } from "./hooks/useDocumentLayout";

export function DocumentLayout() {
  const { doc, loading, error, reload } = useDocumentLayout();

  if (loading) {
    return <p className="muted page-loading">Carregando documento...</p>;
  }

  if (!doc) {
    return (
      <section className="page">
        <p className="error-text">{error || "Documento não encontrado."}</p>
        <Link className="secondary-button" to="/documents">
          Voltar para documentos
        </Link>
      </section>
    );
  }

  const canAccessPanel = doc.access_type === "owner" || doc.access_type === "gerente";

  return (
    <section className="page document-page">
      <div className="doc-breadcrumb">
        <Link to="/documents">← Documentos</Link>
      </div>

      <header className="doc-header">
        <div>
          <h2>{doc.title}</h2>
          <p>{doc.description}</p>
        </div>
        <div className="doc-badges">
          <span className={`badge ${doc.status}`}>{documentStatusLabel[doc.status] ?? doc.status}</span>
          {doc.access_type && <span className="badge neutral">{accessTypeLabel[doc.access_type]}</span>}
        </div>
      </header>

      <nav className="tabs" aria-label="Seções do documento">
        <NavLink to={`/documents/${doc.id}`} end className={({ isActive }) => (isActive ? "tab active" : "tab")}>
          Detalhes e extração
        </NavLink>
        <NavLink to={`/documents/${doc.id}/chat`} className={({ isActive }) => (isActive ? "tab active" : "tab")}>
          Chat
        </NavLink>
        {canAccessPanel && (
          <NavLink to={`/documents/${doc.id}/panel`} className={({ isActive }) => (isActive ? "tab active" : "tab")}>
            Painel de eficácia
          </NavLink>
        )}
      </nav>

      {error && <p className="error-text">{error}</p>}

      <Outlet context={{ doc, reload } satisfies DocumentOutletContext} />
    </section>
  );
}
