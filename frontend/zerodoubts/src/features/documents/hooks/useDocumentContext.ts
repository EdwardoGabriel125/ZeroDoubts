import { useOutletContext } from "react-router";

import type { OwnerDocument } from "../../../types";

export interface DocumentOutletContext {
  doc: OwnerDocument;
  reload: () => Promise<void>;
}

export function useDocumentContext(): DocumentOutletContext {
  return useOutletContext<DocumentOutletContext>();
}
