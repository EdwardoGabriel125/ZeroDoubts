import api from "../../../services/api";
import type {
  DocumentLimits,
  ExtractionStatus,
  OwnerDocument,
  UploadResponse,
} from "../../../types";

export async function listMyDocuments(): Promise<OwnerDocument[]> {
  const response = await api.get("/document/all");
  return response.data as OwnerDocument[];
}

export async function listSharedDocuments(): Promise<OwnerDocument[]> {
  const response = await api.get("/document/shared");
  return response.data as OwnerDocument[];
}

export async function getDocumentLimits(): Promise<DocumentLimits> {
  const response = await api.get("/document/limits");
  return response.data as DocumentLimits;
}

export interface UploadDocumentInput {
  title: string;
  description: string;
  adminUsers: string[];
  viewUsers: string[];
  file: File;
}

export async function uploadDocument(input: UploadDocumentInput): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("title", input.title);
  formData.append("description", input.description);
  formData.append("permission_type", "only_chosen");
  formData.append("doc_upload", input.file);

  for (const userId of input.adminUsers) {
    if (userId.trim()) formData.append("admin_permission_users", userId.trim());
  }
  for (const userId of input.viewUsers) {
    if (userId.trim()) formData.append("view_permission_users", userId.trim());
  }

  const response = await api.post("/document/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data as UploadResponse;
}

export interface JoinDocumentResponse {
  message: string;
  document_id: string;
  relation_type: string;
}

export async function joinDocument(code: string): Promise<JoinDocumentResponse> {
  const response = await api.post("/document/join", { code: Number(code) });
  return response.data as JoinDocumentResponse;
}

export async function getDocument(docId: string): Promise<OwnerDocument> {
  const response = await api.get(`/document/${docId}`);
  return response.data as OwnerDocument;
}

export async function getDocumentStatus(docId: string): Promise<ExtractionStatus> {
  const response = await api.get(`/document/${docId}/status`);
  return response.data as ExtractionStatus;
}

export interface UpdateDocumentInput {
  title?: string;
  description?: string;
  admin_permission_users?: string[];
  view_permission_users?: string[];
}

export async function updateDocument(docId: string, changes: UpdateDocumentInput): Promise<OwnerDocument> {
  await api.patch(`/document/update/${docId}`, changes);
  return getDocument(docId);
}

export async function deleteDocument(docId: string): Promise<void> {
  await api.delete(`/document/delete/${docId}`);
}
