import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router";

import { getApiErrorMessage } from "../../../services/api";
import type { OwnerDocument } from "../../../types";
import { getDocument } from "../api/api";

export function useDocumentLayout() {
  const { docId } = useParams<{ docId: string }>();
  const [doc, setDoc] = useState<OwnerDocument | null>(null);
  const [error, setError] = useState("");
  const [loaded, setLoaded] = useState(() => !docId);

  const reload = useCallback(async () => {
    if (!docId) return;

    try {
      const loadedDoc = await getDocument(docId);
      setDoc(loadedDoc);
      setError("");
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoaded(true);
    }
  }, [docId]);

  useEffect(() => {
    if (!docId) return;

    let active = true;

    (async () => {
      try {
        const loadedDoc = await getDocument(docId);
        if (!active) return;
        setDoc(loadedDoc);
        setError("");
      } catch (err) {
        if (active) setError(getApiErrorMessage(err));
      } finally {
        if (active) setLoaded(true);
      }
    })();

    return () => {
      active = false;
    };
  }, [docId]);

  return { doc, loading: !loaded, error, reload };
}
