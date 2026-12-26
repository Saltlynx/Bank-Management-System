export interface Notification {
  id: string;
  type: string;
  title: string;
  body: string;
  data: Record<string, unknown>;
  read_at: string | null;
  created_at: string;
}
export interface NotificationPreferences {
  email_enabled: boolean;
  sms_enabled: boolean;
}
