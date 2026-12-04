import api from "../../../services/api";
import type {
  AIConfigResponse,
  AIConfigSaveResponse,
  AITone,
  GlossaryCreateResponse,
  GlossaryTerm,
  PanelData,
  PanelQuestionDetail,
  PanelSuggestions,
  RebuildResponse,
} from "../../../types";

export async function getPanel(docId: string): Promise<PanelData> {
  const response = await api.get(`/panel/${docId}`);
  return response.data as PanelData;
}

export async function getPanelQuestion(docId: string, questionId: string): Promise<PanelQuestionDetail> {
  const response = await api.get(`/panel/${docId}/questions/${questionId}`);
  return response.data as PanelQuestionDetail;
}

export async function getAIConfig(docId: string): Promise<AIConfigResponse> {
  const response = await api.get(`/panel/${docId}/ai-config`);
  return response.data as AIConfigResponse;
}

export interface SaveAIConfigInput {
  tone: AITone;
  custom_tone_prompt?: string | null;
  business_context?: string | null;
}

export async function saveAIConfig(docId: string, input: SaveAIConfigInput): Promise<AIConfigSaveResponse> {
  const response = await api.patch(`/panel/${docId}/ai-config`, input);
  return response.data as AIConfigSaveResponse;
}

export async function listGlossary(docId: string): Promise<GlossaryTerm[]> {
  const response = await api.get(`/panel/${docId}/glossary`);
  return response.data as GlossaryTerm[];
}

export async function addGlossaryTerm(
  docId: string,
  input: { term: string; definition?: string },
): Promise<GlossaryCreateResponse> {
  const response = await api.post(`/panel/${docId}/glossary`, input);
  return response.data as GlossaryCreateResponse;
}

export async function generateSuggestions(docId: string): Promise<PanelSuggestions> {
  const response = await api.post(`/panel/${docId}/suggestions`, undefined, {
    skipGlobalErrorHandler: true,
  });
  return response.data as PanelSuggestions;
}

export async function rebuildRag(docId: string, applyGlossary: boolean): Promise<RebuildResponse> {
  const response = await api.patch(`/panel/${docId}/rag/rebuild`, { apply_glossary: applyGlossary });
  return response.data as RebuildResponse;
}
