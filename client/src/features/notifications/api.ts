import { apiClient } from "../../lib/api-client";
import type { Notification, NotificationPreferences } from "./types";

export async function fetchNotifications(
  limit: number,
  offset: number,
  unreadOnly: boolean,
): Promise<Notification[]> {
  const { data } = await apiClient.get<Notification[]>("/notifications", {
    params: { limit, offset, unread_only: unreadOnly },
  });

  return data;
}

export async function fetchUnreadCount(): Promise<number> {
  const { data } = await apiClient.get<{ count: number }>(
    "/notifications/unread-count",
  );

  return data.count;
}

export async function markRead(id: string): Promise<Notification> {
  const { data } = await apiClient.post<Notification>(
    `/notifications/${id}/read`,
  );

  return data;
}

export async function markAllRead(): Promise<void> {
  await apiClient.post("/notifications/read-all");
}

export async function fetchPreferences(): Promise<NotificationPreferences> {
  const { data } = await apiClient.get<NotificationPreferences>(
    "/notifications/preferences",
  );

  return data;
}

export async function savePreferences(
  body: NotificationPreferences,
): Promise<NotificationPreferences> {
  const { data } = await apiClient.put<NotificationPreferences>(
    "/notifications/preferences",
    body,
  );

  return data;
}
