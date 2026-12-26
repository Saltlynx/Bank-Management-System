import { isAxiosError } from "axios";

type ApiErrorBody = { error?: { code?: string; message?: string } };


export function getErrorMessage(error: unknown): string {
  if (isAxiosError(error)) {
    if (!error.response) {
      return "Cannot reach the server. Is the API running?";
    }
    const body = error.response.data as ApiErrorBody | undefined;
    if (body?.error?.message) {
      return body.error.message;
    }
    if (error.response.status === 422) {
      return "Please check the form and try again.";
    }
  }
  return "Something went wrong. Please try again.";
}

export function getErrorCode(error: unknown): string | null {
  if (isAxiosError(error)) {
    const body = error.response?.data as ApiErrorBody | undefined;
    return body?.error?.code ?? null;
  }
  return null;
}
