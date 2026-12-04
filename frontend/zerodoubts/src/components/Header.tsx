import { useState } from "react";
import { Link, NavLink } from "react-router";

import { useAuth } from "../features/auth/hooks/authContext";

export function Header() {
  const { user, signOut } = useAuth();
  const [copiedId, setCopiedId] = useState(false);

  const handleCopyId = async () => {
    if (!user?.id) return;

    try {
      await navigator.clipboard.writeText(user.id);
      setCopiedId(true);
      window.setTimeout(() => setCopiedId(false), 2000);
    } catch {
      window.prompt("Copie seu ID:", user.id);
    }
  };

  return (
    <header className="site-header">
      <Link to="/documents" className="brand">
        <span className="brand-mark">ZD</span>
        <span>
          <strong>ZeroDoubts</strong>
          <small>Conhecimento sem dúvidas</small>
        </span>
      </Link>

      <nav className="header-nav" aria-label="Navegação principal">
        <NavLink to="/documents" className={({ isActive }) => (isActive ? "active" : "")}>
          Documentos
        </NavLink>
      </nav>

      <div className="user-menu">
        {user && (
          <div className="user-info">
            <span className="avatar">{user.name.slice(0, 1).toUpperCase()}</span>
            <span className="user-details">
              <strong>{user.name}</strong>
              <small>{user.email}</small>
              <button
                type="button"
                className="link-button user-id-copy"
                onClick={() => void handleCopyId()}
                title={user.id}
              >
                {copiedId ? "ID copiado!" : "Copiar meu ID"}
              </button>
            </span>
          </div>
        )}
        <button type="button" className="ghost-button" onClick={signOut}>
          Sair
        </button>
      </div>
    </header>
  );
}
