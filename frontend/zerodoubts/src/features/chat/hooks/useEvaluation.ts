import { useState, type FormEvent } from "react";

import { getApiErrorMessage } from "../../../services/api";
import { evaluateMessage } from "../api/api";

export function useEvaluation(messageId: string) {
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState("");
  const [foundAnswer, setFoundAnswer] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true);
    setError("");

    try {
      await evaluateMessage(messageId, {
        rating,
        comment: comment.trim() || undefined,
        found_answer: foundAnswer,
      });
      setDone(true);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return {
    rating,
    setRating,
    comment,
    setComment,
    foundAnswer,
    setFoundAnswer,
    saving,
    error,
    done,
    handleSubmit,
  };
}
