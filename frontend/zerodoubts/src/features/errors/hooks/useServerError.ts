import { useEffect, useState } from "react";

import { SERVER_ERROR_EVENT, type ServerErrorDetail } from "../../../services/api";

export function useServerError() {
  const [error, setError] = useState<ServerErrorDetail | null>(null);

  useEffect(() => {
    const handleServerError = (event: Event) => {
      const detail = (event as CustomEvent<ServerErrorDetail>).detail;
      setError(detail ?? { status: 500, message: "Erro interno no servidor." });
    };

    window.addEventListener(SERVER_ERROR_EVENT, handleServerError);
    return () => window.removeEventListener(SERVER_ERROR_EVENT, handleServerError);
  }, []);

  const clearError = () => setError(null);

  return { error, clearError };
}
