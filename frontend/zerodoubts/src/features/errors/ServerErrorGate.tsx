import type { ReactNode } from "react";

import { ErrorPage } from "./ErrorPage";
import { useServerError } from "./hooks/useServerError";

interface ServerErrorGateProps {
  children: ReactNode;
}

export function ServerErrorGate({ children }: ServerErrorGateProps) {
  const server = useServerError();

  if (server.error) {
    return (
      <ErrorPage status={server.error.status} message={server.error.message} onRetry={server.clearError} />
    );
  }

  return <>{children}</>;
}
