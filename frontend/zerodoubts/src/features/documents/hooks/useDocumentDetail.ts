import { useEffect, useState, type FormEvent } from "react";
import { useNavigate } from "react-router";

import { getApiErrorMessage } from "../../../services/api";
import type { ExtractionStatus } from "../../../types";
import { splitIds } from "../../../utils/format";
import { useDocumentContext } from "./useDocumentContext";
import { deleteDocument, getDocumentStatus, updateDocument } from "../api/api";

export function useDocumentDetail() {
  const { doc, reload } = useDocumentContext();
  const navigate = useNavigate();

  const [status, setStatus] = useState<ExtractionStatus | null>(null);
  const [loadingStatus, setLoadingStatus] = useState(
    () => doc.access_type === "owner" || doc.access_type === "gerente",
  );
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [title, setTitle] = useState(doc.title);
  const [description, setDescription] = useState(doc.description);
  const [adminUsers, setAdminUsers] = useState((doc.admin_permission_users ?? []).join(", "));
  const [viewUsers, setViewUsers] = useState((doc.view_permission_users ?? []).join(", "));
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const isOwner = doc.is_owner === true || doc.access_type === "owner";
  const canAccessPanel = doc.access_type === "owner" || doc.access_type === "gerente";

  useEffect(() => {
    if (!canAccessPanel) return;

    let active = true;

    const loadStatus = async () => {
      try {
        const loaded = await getDocumentStatus(doc.id);
        if (!active) return;
        setStatus(loaded);
        if (loaded.status !== doc.status) {
          void reload();
        }
      } catch (err) {
        if (active) setError(getApiErrorMessage(err));
      } finally {
        if (active) setLoadingStatus(false);
      }
    };

    void loadStatus();

    if (doc.status !== "processando") {
      return () => {
        active = false;
      };
    }

    const timer = window.setInterval(() => void loadStatus(), 5000);

    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [doc.id, doc.status, reload, canAccessPanel]);

  const handleSave = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");

    try {
      await updateDocument(doc.id, {
        title,
        description,
        admin_permission_users: splitIds(adminUsers),
        view_permission_users: splitIds(viewUsers),
      });
      await reload();
      setNotice("Documento atualizado.");
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm(`Excluir o documento "${doc.title}"? Essa ação não pode ser desfeita.`)) {
      return;
    }

    setDeleting(true);
    setError("");

    try {
      await deleteDocument(doc.id);
      navigate("/documents", { replace: true });
    } catch (err) {
      setError(getApiErrorMessage(err));
      setDeleting(false);
    }
  };

  const copyCode = async (value?: number) => {
    if (!value) return;
    try {
      await navigator.clipboard.writeText(String(value));
      setNotice(`Código ${value} copiado.`);
    } catch {
      setNotice(`Não foi possível copiar. O código é ${value}.`);
    }
  };

  return {
    doc,
    status,
    loadingStatus,
    error,
    notice,
    isOwner,
    canAccessPanel,
    title,
    setTitle,
    description,
    setDescription,
    adminUsers,
    setAdminUsers,
    viewUsers,
    setViewUsers,
    saving,
    deleting,
    handleSave,
    handleDelete,
    copyCode,
  };
}
