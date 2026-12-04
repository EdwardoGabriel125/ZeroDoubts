import { useCallback, useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { useNavigate } from "react-router";

import { getApiErrorMessage } from "../../../services/api";
import type {
  DocumentLimits,
  DocumentStatus,
  OwnerDocument,
  UploadResponse,
} from "../../../types";
import { splitIds } from "../../../utils/format";
import {
  getDocumentLimits,
  joinDocument,
  listMyDocuments,
  listSharedDocuments,
  uploadDocument,
} from "../api/api";

type StatusFilter = "todos" | DocumentStatus;
type RelationFilter = "todos" | "gerente" | "visualizador";

export function useDocuments() {
  const navigate = useNavigate();

  const [myDocuments, setMyDocuments] = useState<OwnerDocument[]>([]);
  const [sharedDocuments, setSharedDocuments] = useState<OwnerDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [limits, setLimits] = useState<DocumentLimits | null>(null);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("todos");
  const [relationFilter, setRelationFilter] = useState<RelationFilter>("todos");

  const [showUpload, setShowUpload] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [adminUsers, setAdminUsers] = useState("");
  const [viewUsers, setViewUsers] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [createdCodes, setCreatedCodes] = useState<{ admin: number; view: number; id: string } | null>(null);

  const [joinCode, setJoinCode] = useState("");
  const [joining, setJoining] = useState(false);

  const loadDocuments = useCallback(async () => {
    try {
      const [mine, shared] = await Promise.all([listMyDocuments(), listSharedDocuments()]);
      setMyDocuments(mine);
      setSharedDocuments(shared);
      setError("");
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;

    (async () => {
      try {
        const [mine, shared, loadedLimits] = await Promise.all([
          listMyDocuments(),
          listSharedDocuments(),
          getDocumentLimits().catch(() => null),
        ]);
        if (!active) return;
        setMyDocuments(mine);
        setSharedDocuments(shared);
        if (loadedLimits) setLimits(loadedLimits);
        setError("");
      } catch (err) {
        if (active) setError(getApiErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    })();

    return () => {
      active = false;
    };
  }, []);

  const validateFile = (candidate: File): boolean => {
    if (limits && candidate.size > limits.max_pdf_size_mb * 1024 * 1024) {
      setError(`Arquivo muito grande. O limite é ${limits.max_pdf_size_mb} MB.`);
      return false;
    }

    return true;
  };

  const handleUpload = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!file) {
      setError("Selecione um arquivo PDF.");
      return;
    }

    if (!validateFile(file)) {
      return;
    }

    setUploading(true);
    setError("");
    setNotice("");
    setCreatedCodes(null);

    try {
      const created: UploadResponse = await uploadDocument({
        title: title || file.name,
        description,
        adminUsers: splitIds(adminUsers),
        viewUsers: splitIds(viewUsers),
        file,
      });

      setCreatedCodes({ admin: created.admin_code, view: created.view_code, id: created.document_id });
      setNotice("Documento enviado! O processamento roda em segundo plano.");
      setTitle("");
      setDescription("");
      setAdminUsers("");
      setViewUsers("");
      setFile(null);
      setShowUpload(false);
      await loadDocuments();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const handleJoin = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setJoining(true);
    setError("");
    setNotice("");

    try {
      const result = await joinDocument(joinCode);
      setJoinCode("");
      navigate(`/documents/${result.document_id}`);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setJoining(false);
    }
  };

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const selected = event.target.files?.[0] ?? null;
    setError("");

    if (selected && !validateFile(selected)) {
      event.target.value = "";
      setFile(null);
      return;
    }

    setFile(selected);
  };

  const copyCode = async (value: number) => {
    try {
      await navigator.clipboard.writeText(String(value));
      setNotice(`Código ${value} copiado.`);
    } catch {
      setNotice(`Não foi possível copiar. O código é ${value}.`);
    }
  };

  const filterDocuments = (documents: OwnerDocument[]) => {
    const term = search.trim().toLowerCase();

    return documents.filter((doc) => {
      const matchesTerm =
        !term || doc.title.toLowerCase().includes(term) || doc.description.toLowerCase().includes(term);
      const matchesStatus = statusFilter === "todos" || doc.status === statusFilter;
      return matchesTerm && matchesStatus;
    });
  };

  const filteredMine = filterDocuments(myDocuments);
  const filteredShared = filterDocuments(sharedDocuments).filter(
    (doc) => relationFilter === "todos" || doc.access_type === relationFilter,
  );

  return {
    myDocuments,
    sharedDocuments,
    filteredMine,
    filteredShared,
    loading,
    error,
    notice,
    limits,
    search,
    setSearch,
    statusFilter,
    setStatusFilter,
    relationFilter,
    setRelationFilter,
    showUpload,
    setShowUpload,
    title,
    setTitle,
    description,
    setDescription,
    adminUsers,
    setAdminUsers,
    viewUsers,
    setViewUsers,
    file,
    uploading,
    createdCodes,
    joinCode,
    setJoinCode,
    joining,
    loadDocuments,
    handleUpload,
    handleJoin,
    handleFileChange,
    copyCode,
  };
}
