import { useEvaluation } from "../hooks/useEvaluation";

interface EvaluationFormProps {
  messageId: string;
}

export function EvaluationForm({ messageId }: EvaluationFormProps) {
  const evaluation = useEvaluation(messageId);

  if (evaluation.done) {
    return <p className="success-text small">Avaliação registrada. Obrigado!</p>;
  }

  return (
    <form className="evaluation-form" onSubmit={evaluation.handleSubmit}>
      <span className="muted small">Avalie esta resposta:</span>
      <div className="stars" role="group" aria-label="Nota de 1 a 5">
        {[1, 2, 3, 4, 5].map((value) => (
          <button
            key={value}
            type="button"
            className={value <= evaluation.rating ? "star active" : "star"}
            aria-label={`${value} de 5`}
            aria-pressed={value === evaluation.rating}
            onClick={() => evaluation.setRating(value)}
          >
            ★
          </button>
        ))}
      </div>

      <label className="checkbox-row">
        <input
          type="checkbox"
          checked={evaluation.foundAnswer}
          onChange={(event) => evaluation.setFoundAnswer(event.target.checked)}
        />
        A resposta encontrou o que eu procurava
      </label>

      <input
        value={evaluation.comment}
        maxLength={300}
        placeholder="Comentário (opcional)"
        onChange={(event) => evaluation.setComment(event.target.value)}
      />

      <button type="submit" className="secondary-button" disabled={evaluation.saving}>
        {evaluation.saving ? "Enviando..." : "Enviar avaliação"}
      </button>

      {evaluation.error && <p className="error-text small">{evaluation.error}</p>}
    </form>
  );
}
