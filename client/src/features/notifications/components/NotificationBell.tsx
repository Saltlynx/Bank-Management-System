import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import {
  useMarkAllRead,
  useNotificationStream,
  useNotifications,
  useOpenNotification,
  useUnreadCount,
} from "../hooks";
import { NotificationList } from "./NotificationList";

export function NotificationBell() {
  useNotificationStream();

  const [open, setOpen] = useState(false);
  const container = useRef<HTMLDivElement>(null);
  const unread = useUnreadCount();
  const list = useNotifications(0, false, open);
  const markAll = useMarkAllRead();
  const openNotification = useOpenNotification();

  useEffect(() => {
    if (!open) {
      return;
    }
    function onClick(event: MouseEvent) {
      if (container.current && !container.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const count = unread.data ?? 0;
  const items = (list.data ?? []).slice(0, 8);

  return (
    <div ref={container} className="relative">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-label={count > 0 ? `Notifications, ${count} unread` : "Notifications"}
        aria-expanded={open}
        className="relative rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-100"
      >
        Alerts
        {count > 0 && (
          <span className="absolute -right-2 -top-2 min-w-5 rounded-full bg-red-600 px-1.5 py-0.5 text-center text-xs font-semibold text-white">
            {count > 99 ? "99+" : count}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 z-40 mt-2 w-80 max-w-[90vw] overflow-hidden rounded-xl bg-white shadow-lg ring-1 ring-slate-200">
          <div className="flex items-center justify-between border-b border-slate-100 px-4 py-2">
            <span className="text-sm font-semibold text-slate-800">Notifications</span>
            <button
              type="button"
              disabled={count === 0 || markAll.isPending}
              onClick={() => markAll.mutate()}
              className="text-xs text-blue-600 hover:underline disabled:opacity-50"
            >
              Mark all as read
            </button>
          </div>

          <div className="max-h-96 overflow-y-auto">
            {list.isPending && <p className="p-4 text-sm text-slate-600">Loading...</p>}
            {list.data && items.length === 0 && (
              <p className="p-4 text-sm text-slate-600">You have no notifications.</p>
            )}
            {items.length > 0 && (
              <NotificationList
                notifications={items}
                onOpen={(notification) => {
                  openNotification(notification);
                  setOpen(false);
                }}
              />
            )}
          </div>

          <Link
            to="/notifications"
            onClick={() => setOpen(false)}
            className="block border-t border-slate-100 px-4 py-2 text-center text-sm text-blue-600 hover:bg-slate-50"
          >
            See all
          </Link>
        </div>
      )}
    </div>
  );
}
