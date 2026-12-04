export interface ErrorPageContent {
  title: string;
  message: string;
}

const ERROR_PAGE_CONTENT: Record<number, ErrorPageContent> = {
  400: {
    title: "Requisição inválida",
    message: "Os dados enviados não puderam ser processados. Revise as informações e tente novamente.",
  },
  401: {
    title: "Sessão expirada",
    message: "Sua sessão não é mais válida. Entre novamente para continuar.",
  },
  403: {
    title: "Acesso negado",
    message: "Você não tem permissão para acessar este recurso.",
  },
  404: {
    title: "Página não encontrada",
    message: "O endereço acessado não existe ou o recurso foi removido.",
  },
  409: {
    title: "Conflito de dados",
    message: "A operação não pôde ser concluída porque o recurso já foi alterado ou já existe.",
  },
  422: {
    title: "Dados inválidos",
    message: "Alguns campos enviados não são válidos. Corrija-os e tente novamente.",
  },
  500: {
    title: "Algo deu errado",
    message: "O servidor encontrou um problema ao processar sua solicitação. Tente novamente em instantes.",
  },
  502: {
    title: "Serviço indisponível",
    message: "Um serviço externo necessário para concluir a operação não respondeu corretamente.",
  },
  503: {
    title: "Serviço indisponível",
    message: "Não foi possível conectar ao servidor. Verifique se o backend está em execução e tente novamente.",
  },
  504: {
    title: "Tempo esgotado",
    message: "O servidor demorou demais para responder. Tente novamente em instantes.",
  },
};

export function getErrorPageContent(status: number): ErrorPageContent {
  return (
    ERROR_PAGE_CONTENT[status] ?? {
      title: "Algo deu errado",
      message: `A solicitação não pôde ser concluída (status ${status}). Tente novamente.`,
    }
  );
}
