import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";

import { useEventStream } from "../../hooks/useEventSource";
import {
  fetchNotifications,
  fetchUnreadCount,
  fetchPreferences,
  markAllRead,
  markRead,
  savePreferences,
} from "./api";
import type { Notification } from "./types";

export const NOTIFICATIONS_PAGE_SIZE = 20;

export function useNotifications(
  page: number,
  unreadOnly: boolean,
  enabled = true,
) {
  return useQuery({
    queryKey: ["notifications", "list", page, unreadOnly],
    queryFn: () =>
      fetchNotifications(
        NOTIFICATIONS_PAGE_SIZE,
        page * NOTIFICATIONS_PAGE_SIZE,
        unreadOnly,
      ),
    enabled,
    placeholderData: keepPreviousData,
  });
}

export function useUnreadCount() {
  return useQuery({
    queryKey: ["notifications", "unread"],
    queryFn: fetchUnreadCount,
    refetchInterval: 60_000,
  });
}

// When the server pushes a message, refresh the bell and the lists.
export function useNotificationStream(): void {
  const queryClient = useQueryClient();

  useEventStream("/api/v1/notifications/stream", () => {
    void queryClient.invalidateQueries({ queryKey: ["notifications"] });
  });
}

export function useMarkRead() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: markRead,
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["notifications"] }),
  });
}

export function useMarkAllRead() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: markAllRead,
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["notifications"] }),
  });
}

// Only an in-app path such as "/customers/123" is followed.
function safeLink(notification: Notification): string | null {
  const link = notification.data.link;

  return typeof link === "string" && /^\/(?!\/)/.test(link) ? link : null;
}

export function useOpenNotification(): (
  notification: Notification,
) => void {
  const navigate = useNavigate();
  const markReadMutation = useMarkRead();

  return (notification) => {
    if (!notification.read_at) {
      markReadMutation.mutate(notification.id);
    }

    const link = safeLink(notification);

    if (link) {
      navigate(link);
    }
  };
}

export function usePreferences() {
  return useQuery({
    queryKey: ["notification-preferences"],
    queryFn: fetchPreferences,
  });
}

export function useSavePreferences() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: savePreferences,
    onSuccess: (data) => {
      queryClient.setQueryData(["notification-preferences"], data);
    },
  });
}

