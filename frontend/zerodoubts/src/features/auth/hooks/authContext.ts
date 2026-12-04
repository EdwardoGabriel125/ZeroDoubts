import { createContext, useContext } from "react";

import type { Session, User } from "../../../types";

export interface AuthContextValue {
  session: Session | null;
  user: User | null;
  authenticated: boolean;
  loading: boolean;
  signIn: (email: string, password: string) => Promise<Session>;
  signUp: (name: string, email: string, password: string) => Promise<Session>;
  signOut: () => void;
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth precisa ser usado dentro de AuthProvider.");
  }
  return context;
}
