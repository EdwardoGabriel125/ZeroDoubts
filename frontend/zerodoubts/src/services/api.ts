import axios from "axios";

declare module "axios" {
  export interface AxiosRequestConfig {
    /**
     * Quando true, um erro desta requisição não abre a tela global de erro.
     * Use em fluxos que tratam o erro localmente, como o chat.
     */
    skipGlobalErrorHandler?: boolean;
  }
}

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export const SESSION_STORAGE_KEY = "zerodoubts.session";

const api = axios.create({
  baseURL: API_URL,
  headers: {
    Accept: "application/json",
  },
});

export const UNAUTHORIZED_EVENT = "zerodoubts:unauthorized";
export const SERVER_ERROR_EVENT = "zerodoubts:server-error";

export interface ServerErrorDetail {
  status: number;
  message: string;
}

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status: number | undefined = error?.response?.status;
    const hasSession = localStorage.getItem(SESSION_STORAGE_KEY);
    const skipGlobalErrorHandler = Boolean(error?.config?.skipGlobalErrorHandler);

    if (status === 401 && hasSession) {
      localStorage.removeItem(SESSION_STORAGE_KEY);
      window.dispatchEvent(new Event(UNAUTHORIZED_EVENT));
    }

    if (!skipGlobalErrorHandler && typeof status === "number" && status >= 500) {
      const detail = error?.response?.data?.detail;
      const message =
        typeof detail === "string" && detail
          ? detail
          : error?.response?.data?.message || "Erro interno no servidor.";

      window.dispatchEvent(
        new CustomEvent<ServerErrorDetail>(SERVER_ERROR_EVENT, {
          detail: { status, message },
        }),
      );
    }

    if (!skipGlobalErrorHandler && error?.code === "ERR_NETWORK") {
      window.dispatchEvent(
        new CustomEvent<ServerErrorDetail>(SERVER_ERROR_EVENT, {
          detail: {
            status: 503,
            message: "Não foi possível conectar ao servidor. Verifique se o backend está em execução.",
          },
        }),
      );
    }

    return Promise.reject(error);
  },
);

api.interceptors.request.use((config) => {
  const rawSession = localStorage.getItem(SESSION_STORAGE_KEY);
  if (rawSession) {
    try {
      const session = JSON.parse(rawSession) as { token?: string };
      if (session.token) {
        config.headers.Authorization = `Bearer ${session.token}`;
      }
    } catch {
      localStorage.removeItem(SESSION_STORAGE_KEY);
    }
  }
  return config;
});

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    const message = error.response?.data?.message;

    if (typeof message === "string" && message) return message;
    if (typeof detail === "string" && detail) return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0] as { msg?: string };
      if (first?.msg) return first.msg;
    }
    if (error.code === "ERR_NETWORK") {
      return "Não foi possível conectar ao backend. Ele está rodando em http://localhost:8000?";
    }
    return error.message;
  }

  if (error instanceof Error) return error.message;
  return "Erro inesperado.";
}

export default api;
