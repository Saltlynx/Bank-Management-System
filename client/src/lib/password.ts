// Mirrors the main rules in server/app/utils/validators.py for instant feedback.
// The server is the real judge: it also rejects common passwords.
export const MIN_PASSWORD_LENGTH = 8;

export interface PasswordCheck {
  label: string;
  ok: boolean;
}

const CLASSES = [/[a-z]/, /[A-Z]/, /\d/, /[^A-Za-z0-9]/];

function classCount(password: string): number {
  return CLASSES.filter((pattern) => pattern.test(password)).length;
}

export function checkPassword(password: string): PasswordCheck[] {
  return [
    {
      label: `At least ${MIN_PASSWORD_LENGTH} characters`,
      ok: password.length >= MIN_PASSWORD_LENGTH,
    },
    {
      label: "Three of: lowercase, uppercase, digit, symbol",
      ok: classCount(password) >= 3,
    },
  ];
}

export function isPasswordAcceptable(password: string): boolean {
  return checkPassword(password).every((check) => check.ok);
}

export type Strength = "empty" | "weak" | "good" | "strong";

export function passwordStrength(password: string): Strength {
  if (password.length === 0) {
    return "empty";
  }
  if (!isPasswordAcceptable(password)) {
    return "weak";
  }
  return password.length >= 12 && classCount(password) === 4 ? "strong" : "good";
}
