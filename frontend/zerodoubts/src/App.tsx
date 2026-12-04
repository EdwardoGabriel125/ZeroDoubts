import { BrowserRouter, Navigate, Route, Routes } from "react-router";

import { AppLayout } from "./components/AppLayout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import AuthPage from "./features/auth/routes/AuthPage";
import { ChatPage } from "./features/chat/ChatPage";
import { DocumentDetailPage } from "./features/documents/DocumentDetailPage";
import { DocumentLayout } from "./features/documents/DocumentLayout";
import DocumentsPage from "./features/documents/DocumentsPage";
import { ErrorBoundary } from "./features/errors/ErrorBoundary";
import { ErrorPage } from "./features/errors/ErrorPage";
import { ServerErrorGate } from "./features/errors/ServerErrorGate";
import { PanelPage } from "./features/panel/PanelPage";

function App() {
  return (
    <BrowserRouter>
      <ErrorBoundary>
        <ServerErrorGate>
          <Routes>
            <Route path="/login" element={<AuthPage initialMode="login" />} />
            <Route path="/register" element={<AuthPage initialMode="register" />} />

            <Route element={<ProtectedRoute />}>
              <Route element={<AppLayout />}>
                <Route path="/documents" element={<DocumentsPage />} />

                <Route path="/documents/:docId" element={<DocumentLayout />}>
                  <Route index element={<DocumentDetailPage />} />
                  <Route path="chat" element={<ChatPage />} />
                  <Route path="chat/:chatId" element={<ChatPage />} />
                  <Route path="panel" element={<PanelPage />} />
                </Route>

                <Route path="*" element={<ErrorPage status={404} />} />
              </Route>
            </Route>

            <Route path="/" element={<Navigate to="/documents" replace />} />
          </Routes>
        </ServerErrorGate>
      </ErrorBoundary>
    </BrowserRouter>
  );
}

export default App;
