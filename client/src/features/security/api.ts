import { apiClient } from "../../lib/api-client";

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export async function changePassword(body: ChangePasswordRequest): Promise<void> {
  await apiClient.post("/auth/change-password", body);
}
