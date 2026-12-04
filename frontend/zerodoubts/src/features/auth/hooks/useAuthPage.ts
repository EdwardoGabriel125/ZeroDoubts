import { useState } from "react";
import { useLocation, useNavigate } from "react-router";

import { getApiErrorMessage } from "../../../services/api";
import type { AuthMode } from "../components/AuthForm";
import { useAuth } from "./authContext";

interface AuthLocationState {
  from?: string;
}

export function useAuthPage(initialMode: AuthMode = "login") {
  const navigate = useNavigate();
  const location = useLocation();
  const { authenticated, signIn, signUp } = useAuth();

  const [mode, setMode] = useState<AuthMode>(initialMode);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const changeMode = (nextMode: AuthMode) => {
    setMode(nextMode);
    setError("");
  };

  const handleSubmit = async (data: { name: string; email: string; password: string }) => {
    setLoading(true);
    setError("");

    try {
      if (mode === "login") {
        await signIn(data.email, data.password);
      } else {
        await signUp(data.name, data.email, data.password);
      }

      const state = location.state as AuthLocationState | null;
      navigate(state?.from ?? "/documents", { replace: true });
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return {
    authenticated,
    mode,
    changeMode,
    loading,
    error,
    handleSubmit,
  };
}
