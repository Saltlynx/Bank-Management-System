import { formatDateTime } from "../../../lib/format";
import type { Notification } from "../types";

export function NotificationList({
  notifications,
  onOpen,
}: {
  notifications: Notification[];
  onOpen: (notification: Notification) => void;
}) {
  return (
    <ul className="divide-y divide-slate-100">
      {notifications.map((notification) => {
        const unread = notification.read_at === null;
        return (
          <li key={notification.id}>
            <button
              type="button"
              onClick={() => onOpen(notification)}
              className={`flex w-full gap-3 px-4 py-3 text-left hover:bg-slate-50 ${
                unread ? "bg-blue-50/50" : ""
              }`}
            >
              <span
                aria-hidden="true"
                className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${
                  unread ? "bg-blue-600" : "bg-transparent"
                }`}
              />
              <span className="min-w-0 flex-1">
                <span className="block text-sm font-medium text-slate-800">
                  {notification.title}
                  {unread && <span className="sr-only"> (unread)</span>}
                </span>
                <span className="block text-sm text-slate-600">{notification.body}</span>
                <span className="mt-0.5 block text-xs text-slate-400">
                  {formatDateTime(notification.created_at)}
                </span>
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
