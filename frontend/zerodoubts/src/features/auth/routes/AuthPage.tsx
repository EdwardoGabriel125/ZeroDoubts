import { Navigate } from "react-router";

import { AuthForm, type AuthMode } from "../components/AuthForm";
import { useAuthPage } from "../hooks/useAuthPage";

interface AuthPageProps {
  initialMode?: AuthMode;
}

const AuthPage = ({ initialMode = "login" }: AuthPageProps) => {
  const auth = useAuthPage(initialMode);

  if (auth.authenticated) {
    return <Navigate to="/documents" replace />;
  }

  return (
    <main className="auth-page">
      <section className="auth-card">
        <div className="brand">
          <span className="brand-mark">ZD</span>
          <div>
            <h1>ZeroDoubts</h1>
            <p>Pergunte ao documento. Sem dúvidas.</p>
          </div>
        </div>

        <div className="auth-tabs">
          <button
            type="button"
            className={auth.mode === "login" ? "active" : ""}
            onClick={() => auth.changeMode("login")}
          >
            Entrar
          </button>
          <button
            type="button"
            className={auth.mode === "register" ? "active" : ""}
            onClick={() => auth.changeMode("register")}
          >
            Criar conta
          </button>
        </div>

        <AuthForm mode={auth.mode} loading={auth.loading} error={auth.error} onSubmit={auth.handleSubmit} />

        <p className="auth-hint">
          {auth.mode === "login"
            ? "Ainda não tem conta? Use a aba Criar conta."
            : "Já tem conta? Use a aba Entrar."}
        </p>
      </section>
    </main>
  );
};

export default AuthPage;
