import { useCallback, useEffect, useState, type FormEvent } from "react";

import { getApiErrorMessage } from "../../../services/api";
import type {
  AITone,
  PanelData,
  PanelQuestionDetail,
  PanelSuggestions,
} from "../../../types";
import { useDocumentContext } from "../../documents/hooks/useDocumentContext";
import {
  addGlossaryTerm,
  generateSuggestions,
  getAIConfig,
  getPanel,
  getPanelQuestion,
  rebuildRag,
  saveAIConfig,
} from "../api/api";

interface LoadPanelOptions {
  syncConfig?: boolean;
}

export function usePanel() {
  const { doc, reload } = useDocumentContext();

  const [panel, setPanel] = useState<PanelData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [tone, setTone] = useState<AITone>("formal");
  const [customTone, setCustomTone] = useState("");
  const [businessContext, setBusinessContext] = useState("");
  const [savingConfig, setSavingConfig] = useState(false);

  const [term, setTerm] = useState("");
  const [definition, setDefinition] = useState("");
  const [savingGlossary, setSavingGlossary] = useState(false);

  const [questionDetail, setQuestionDetail] = useState<PanelQuestionDetail | null>(null);
  const [loadingQuestion, setLoadingQuestion] = useState(false);

  const [suggestions, setSuggestions] = useState<PanelSuggestions | null>(null);
  const [loadingSuggestions, setLoadingSuggestions] = useState(false);

  const [applyGlossary, setApplyGlossary] = useState(true);
  const [rebuilding, setRebuilding] = useState(false);

  const loadPanel = useCallback(
    async (options: LoadPanelOptions = {}) => {
      try {
        const [data, config] = await Promise.all([getPanel(doc.id), getAIConfig(doc.id)]);
        setPanel(data);

        if (options.syncConfig) {
          setTone(config.config.tone);
          setCustomTone(config.config.custom_tone_prompt ?? "");
          setBusinessContext(config.config.business_context ?? "");
        }
      } catch (err) {
        setError(getApiErrorMessage(err));
      }
    },
    [doc.id],
  );

  useEffect(() => {
    let active = true;

    (async () => {
      try {
        const [data, config] = await Promise.all([getPanel(doc.id), getAIConfig(doc.id)]);
        if (!active) return;
        setPanel(data);
        setTone(config.config.tone);
        setCustomTone(config.config.custom_tone_prompt ?? "");
        setBusinessContext(config.config.business_context ?? "");
      } catch (err) {
        if (active) setError(getApiErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    })();

    return () => {
      active = false;
    };
  }, [doc.id]);

  const rebuildStatus = panel?.metrics.rag_rebuild_status;
  const processingStatus = panel?.processing?.status;
  useEffect(() => {
    if (
      rebuildStatus !== "processando" &&
      processingStatus !== "processando" &&
      doc.status !== "processando"
    ) {
      return;
    }

    const timer = window.setInterval(() => {
      void loadPanel();
      void reload();
    }, 5000);

    return () => window.clearInterval(timer);
  }, [loadPanel, reload, rebuildStatus, processingStatus, doc.status]);

  const handleSaveConfig = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSavingConfig(true);
    setError("");
    setNotice("");

    try {
      await saveAIConfig(doc.id, {
        tone,
        custom_tone_prompt: customTone.trim() || null,
        business_context: businessContext.trim() || null,
      });
      setNotice("Configuração da IA salva.");
      await loadPanel({ syncConfig: true });
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSavingConfig(false);
    }
  };

  const handleAddGlossary = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSavingGlossary(true);
    setError("");
    setNotice("");

    try {
      await addGlossaryTerm(doc.id, { term, definition: definition.trim() || undefined });
      setTerm("");
      setDefinition("");
      setNotice("Termo adicionado ao glossário.");
      await loadPanel();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSavingGlossary(false);
    }
  };

  const handleInvestigate = async (questionId: string) => {
    setLoadingQuestion(true);
    setError("");

    try {
      const detail = await getPanelQuestion(doc.id, questionId);
      setQuestionDetail(detail);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoadingQuestion(false);
    }
  };

  const handleSuggestions = async () => {
    setLoadingSuggestions(true);
    setError("");
    setNotice("");

    try {
      const data = await generateSuggestions(doc.id);
      setSuggestions(data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoadingSuggestions(false);
    }
  };

  const handleRebuild = async () => {
    setRebuilding(true);
    setError("");
    setNotice("");

    try {
      await rebuildRag(doc.id, applyGlossary);
      setNotice("Reprocessamento do RAG iniciado. O status atualiza sozinho.");
      await reload();
      await loadPanel();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setRebuilding(false);
    }
  };

  const isOwner = panel?.access_type === "owner" || doc.access_type === "owner";

  return {
    doc,
    panel,
    loading,
    error,
    notice,
    tone,
    setTone,
    customTone,
    setCustomTone,
    businessContext,
    setBusinessContext,
    savingConfig,
    term,
    setTerm,
    definition,
    setDefinition,
    savingGlossary,
    questionDetail,
    setQuestionDetail,
    loadingQuestion,
    suggestions,
    loadingSuggestions,
    applyGlossary,
    setApplyGlossary,
    rebuilding,
    isOwner,
    loadPanel,
    handleSaveConfig,
    handleAddGlossary,
    handleInvestigate,
    handleSuggestions,
    handleRebuild,
  };
}
