import { NavLink } from "react-router";

export function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-section">
        <span className="sidebar-heading">Navegação</span>
        <nav className="sidebar-nav">
          <NavLink to="/documents" end className={({ isActive }) => (isActive ? "active" : "")}>
            Meus documentos
          </NavLink>
        </nav>
      </div>

      <p className="sidebar-footer">
        ZeroDoubts · extração de PDF + RAG com controle de acesso.
      </p>
    </aside>
  );
}
