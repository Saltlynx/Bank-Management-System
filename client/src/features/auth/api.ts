import { apiClient } from "../../lib/api-client";
import type { LoginRequest, TokenResponse, User } from "./types";

export async function login(credentials: LoginRequest): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>(
    "/auth/login",
    credentials,
  );
  return data;
}

export async function fetchMe(): Promise<User> {
  const { data } = await apiClient.get<User>("/auth/me");
  return data;
}

export async function logout(): Promise<void> {
  await apiClient.post("/auth/logout");
}

export async function forgotPassword(email: string): Promise<void> {
  await apiClient.post("/auth/forgot-password", { email });
}

export interface ResetPasswordRequest {
  email: string;
  code: string;
  new_password: string;
}

export async function resetPassword(
  body: ResetPasswordRequest,
): Promise<void> {
  await apiClient.post("/auth/reset-password", body);
}

export interface ActivateAccountRequest {
  email: string;
  code: string;
  password: string;
}

export async function activateAccount(
  body: ActivateAccountRequest,
): Promise<void> {
  await apiClient.post("/auth/activate", body);
}

