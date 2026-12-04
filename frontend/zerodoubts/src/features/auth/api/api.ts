import api from "../../../services/api";
import type { Session, User } from "../../../types";

export async function login_api(email: string, password: string): Promise<Session> {
  const response = await api.post("/auth/login", { email, password });
  return {
    token: response.data.token,
    user: response.data.user as User,
  };
}

export async function register_api(name: string, email: string, password: string): Promise<User> {
  const response = await api.post("/auth/register", { name, email, password });
  return response.data.user as User;
}
