import type { ProcessingProgress, ProcessingStage } from "../types";
import { formatNumber, formatPercent, processingStageLabel } from "../utils/format";

const STAGE_ORDER: ProcessingStage[] = [
  "iniciando",
  "extraindo",
  "dividindo",
  "gerando_embeddings",
  "salvando",
  "concluido",
];

interface ProcessingProgressCardProps {
  processing?: ProcessingProgress | null;
  title?: string;
  showCompleted?: boolean;
}

function stageIndexFromProgress(progress: number): number {
  if (progress < 5) return 0;
  if (progress < 50) return 1;
  if (progress < 55) return 2;
  if (progress < 95) return 3;
  if (progress < 100) return 4;
  return 5;
}

export function ProcessingProgressCard({
  processing,
  title,
  showCompleted = false,
}: ProcessingProgressCardProps) {
  if (!processing) return null;

  const failed = processing.status === "falhou" || processing.stage === "falhou";
  const completed = processing.status === "concluido" && !failed;

  if (!processing.status && !failed) return null;
  if (!failed && !completed && processing.status !== "processando") return null;
  if (completed && !showCompleted) return null;

  const currentIndex = failed
    ? stageIndexFromProgress(processing.progress_percent)
    : Math.max(STAGE_ORDER.indexOf(processing.stage), 0);
  const percent = Math.max(0, Math.min(100, Number(processing.progress_percent) || 0));
  const headline =
    title ??
    (processing.is_rebuild ? "Reprocessando o RAG" : "Processando documento");

  return (
    <section className="card processing-card">
      <div className="processing-header">
        <div>
          <h3>{headline}</h3>
          <p className="muted small">
            {failed
              ? processing.message || "O processamento falhou."
              : completed
                ? "Processamento concluído."
                : processing.message || "Preparando o processamento..."}
          </p>
        </div>
        <span className={`badge ${failed ? "falhou" : completed ? "concluido" : "processando"}`}>
          {failed ? "Falhou" : completed ? "Concluído" : `${Math.round(percent)}%`}
        </span>
      </div>

      <div
        className={`progress-track${failed ? " failed" : ""}`}
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
        aria-label="Progresso do processamento"
      >
        <div className="progress-bar" style={{ width: `${percent}%` }} />
      </div>

      <ol className="processing-steps">
        {STAGE_ORDER.map((stage, index) => {
          const state =
            failed && index === currentIndex
              ? "failed"
              : completed || index < currentIndex
                ? "done"
                : index === currentIndex
                  ? "active"
                  : "pending";

          return (
            <li key={stage} className={`processing-step ${state}`}>
              <span className="processing-step-dot" aria-hidden="true" />
              <span>{processingStageLabel[stage]}</span>
            </li>
          );
        })}
      </ol>

      <dl className="processing-metrics">
        <div>
          <dt>Páginas</dt>
          <dd>
            {formatNumber(processing.processed_pages)} / {formatNumber(processing.total_pages)}
          </dd>
        </div>
        <div>
          <dt>Chunks</dt>
          <dd>
            {formatNumber(processing.processed_chunks)} / {formatNumber(processing.total_chunks)}
          </dd>
        </div>
        <div>
          <dt>Páginas com OCR</dt>
          <dd>{formatNumber(processing.ocr_pages)}</dd>
        </div>
        <div>
          <dt>Progresso</dt>
          <dd>{formatPercent(percent / 100)}</dd>
        </div>
      </dl>
    </section>
  );
}
