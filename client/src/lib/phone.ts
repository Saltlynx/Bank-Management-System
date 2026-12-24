const MOBILE = /^(?:\+251|00251|251|0)?([79]\d{8})$/;

// "0911 223 344" becomes "+251911223344", or null if it is not a mobile number.
export function normalizePhone(value: string): string | null {
  const match = MOBILE.exec(value.replace(/[\s\-().]/g, ""));
  return match ? `+251${match[1]}` : null;
}

// "+251911223344" becomes "+251 911 223 344".
export function formatPhone(value: string): string {
  const match = /^\+251(\d{3})(\d{3})(\d{3})$/.exec(value);
  return match ? `+251 ${match[1]} ${match[2]} ${match[3]}` : value;
}
