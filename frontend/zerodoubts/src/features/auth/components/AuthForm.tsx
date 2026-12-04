import { useState, type FormEvent } from "react";

export type AuthMode = "login" | "register";

interface AuthFormProps {
  mode: AuthMode;
  loading: boolean;
  error: string;
  onSubmit: (data: { name: string; email: string; password: string }) => Promise<void>;
}

export const AuthForm = ({ mode, loading, error, onSubmit }: AuthFormProps) => {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void onSubmit({ name, email, password });
  };

  return (
    <form className="auth-form" onSubmit={handleSubmit}>
      {mode === "register" && (
        <label>
          Nome
          <input
            type="text"
            value={name}
            minLength={2}
            maxLength={80}
            required
            placeholder="Seu nome"
            onChange={(event) => setName(event.target.value)}
          />
        </label>
      )}

      <label>
        E-mail
        <input
          type="email"
          value={email}
          required
          placeholder="voce@empresa.com"
          onChange={(event) => setEmail(event.target.value)}
        />
      </label>

      <label>
        Senha
        <input
          type="password"
          value={password}
          minLength={8}
          maxLength={100}
          required
          placeholder="Mínimo de 8 caracteres"
          onChange={(event) => setPassword(event.target.value)}
        />
      </label>

      {error && <p className="error-text">{error}</p>}

      <button type="submit" className="primary-button" disabled={loading}>
        {loading ? "Aguarde..." : mode === "login" ? "Entrar" : "Criar conta"}
      </button>
    </form>
  );
};
