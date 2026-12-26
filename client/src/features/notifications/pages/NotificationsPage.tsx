import { useState } from "react";

import { getErrorMessage } from "../../../lib/errors";
import { PreferencesForm } from "../components/PreferencesForm";
import { NotificationList } from "../components/NotificationList";
import {
  NOTIFICATIONS_PAGE_SIZE,
  useMarkAllRead,
  useNotifications,
  useOpenNotification,
  useUnreadCount,
} from "../hooks";

export default function NotificationsPage() {
  const [page, setPage] = useState(0);
  const [unreadOnly, setUnreadOnly] = useState(false);

  const { data, isPending, isError, error, isPlaceholderData } =
    useNotifications(page, unreadOnly);

  const unread = useUnreadCount();
  const markAll = useMarkAllRead();
  const openNotification = useOpenNotification();

  const hasNextPage = (data?.length ?? 0) === NOTIFICATIONS_PAGE_SIZE;

  return (
    <section>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-slate-800">Notifications</h1>

        <button
          type="button"
          disabled={(unread.data ?? 0) === 0 || markAll.isPending}
          onClick={() => markAll.mutate()}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-100 disabled:opacity-50"
        >
          Mark all as read
        </button>
      </div>

      <div className="mt-4">
        <PreferencesForm />
      </div>

      <label className="mt-4 flex items-center gap-2 text-sm text-slate-700">
        <input
          type="checkbox"
          checked={unreadOnly}
          onChange={(e) => {
            setUnreadOnly(e.target.checked);
            setPage(0);
          }}
        />
        Show unread only
      </label>

      <div className="mt-6">
        {isPending && (
          <p className="text-slate-600">Loading notifications...</p>
        )}

        {isError && (
          <p
            role="alert"
            className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"
          >
            {getErrorMessage(error)}
          </p>
        )}

        {data && data.length === 0 && (
          <p className="rounded-xl bg-white p-6 text-slate-600 shadow">
            {page > 0 ? "No more notifications." : "You have no notifications."}
          </p>
        )}

        {data && data.length > 0 && (
          <div className="overflow-hidden rounded-xl bg-white shadow">
            <NotificationList
              notifications={data}
              onOpen={openNotification}
            />
          </div>
        )}
      </div>

      <div className="mt-4 flex items-center gap-3">
        <button
          type="button"
          disabled={page === 0 || isPlaceholderData}
          onClick={() => setPage((p) => p - 1)}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-100 disabled:opacity-50"
        >
          Previous
        </button>

        <span className="text-sm text-slate-600">Page {page + 1}</span>

        <button
          type="button"
          disabled={!hasNextPage || isPlaceholderData}
          onClick={() => setPage((p) => p + 1)}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-100 disabled:opacity-50"
        >
          Next
        </button>
      </div>
    </section>
  );
}

