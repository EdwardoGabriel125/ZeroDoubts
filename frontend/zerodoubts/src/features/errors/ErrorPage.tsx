import { Link } from "react-router";

import { getErrorPageContent } from "./errorPageContent";

interface ErrorPageProps {
  status: number;
  message?: string;
  onRetry?: () => void;
}

export function ErrorPage({ status, message, onRetry }: ErrorPageProps) {
  const content = getErrorPageContent(status);

  return (
    <section className="error-page">
      <div className="error-card">
        <span className="error-code">{status}</span>
        <h1>{content.title}</h1>
        <p>{message ?? content.message}</p>

        <div className="error-actions">
          {onRetry && (
            <button type="button" className="primary-button" onClick={onRetry}>
              Tentar novamente
            </button>
          )}
          <Link className="secondary-button" to="/documents">
            Voltar para documentos
          </Link>
        </div>
      </div>
    </section>
  );
}
