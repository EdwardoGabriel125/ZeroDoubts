import type {
  AccessType,
  AITone,
  DocumentStatus,
  ExtractionQuality,
  PermissionType,
  ProcessingStage,
} from "../types";

export const documentStatusLabel: Record<DocumentStatus, string> = {
  processando: "Processando",
  concluido: "Pronto",
  falhou: "Falhou",
};

export const extractionQualityLabel: Record<ExtractionQuality, string> = {
  boa: "Boa",
  parcial: "Parcial",
  baixa: "Baixa",
  pendente: "Pendente",
  falhou: "Falhou",
};

export const processingStageLabel: Record<ProcessingStage, string> = {
  iniciando: "Iniciando",
  extraindo: "Extraindo texto",
  dividindo: "Dividindo em chunks",
  gerando_embeddings: "Gerando embeddings",
  salvando: "Salvando no banco",
  concluido: "Concluído",
  falhou: "Falhou",
};

export const accessTypeLabel: Record<AccessType, string> = {
  owner: "Dono do documento",
  gerente: "Gerente",
  visualizador: "Visualizador",
  public: "Acesso público",
};

export const permissionTypeLabel: Record<PermissionType, string> = {
  only_chosen: "Somente escolhidos",
};

export const toneLabel: Record<AITone, string> = {
  formal: "Formal",
  coloquial: "Coloquial",
  meio_termo: "Meio termo",
  personalizado: "Personalizado",
};

export function formatDateTime(value?: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString("pt-BR");
}

export function formatDate(value?: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("pt-BR");
}

export function formatPercent(value?: number | null): string {
  if (value === null || value === undefined) return "—";
  return `${(value * 100).toFixed(1)}%`;
}

export function formatNumber(value?: number | null): string {
  if (value === null || value === undefined) return "—";
  return value.toLocaleString("pt-BR");
}

export function formatScore(value?: number | null): string {
  if (value === null || value === undefined) return "—";
  return value.toFixed(2);
}

export function splitIds(value: string): string[] {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}
