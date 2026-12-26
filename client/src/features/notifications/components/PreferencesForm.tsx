import { getErrorMessage } from "../../../lib/errors";
import { usePreferences, useSavePreferences } from "../hooks";

export function PreferencesForm() {
  const preferences = usePreferences();
  const save = useSavePreferences();

  if (!preferences.data) {
    return null;
  }
  const current = preferences.data;

  return (
    <div className="mb-6 max-w-md space-y-2 rounded-xl bg-white p-4 shadow">
      <h2 className="text-sm font-semibold text-slate-800">Money alerts also go to</h2>
      <label className="flex items-center gap-2 text-sm text-slate-700">
        <input
          type="checkbox"
          checked={current.email_enabled}
          disabled={save.isPending}
          onChange={(e) => save.mutate({ ...current, email_enabled: e.target.checked })}
        />
        Email
      </label>
      <label className="flex items-center gap-2 text-sm text-slate-700">
        <input
          type="checkbox"
          checked={current.sms_enabled}
          disabled={save.isPending}
          onChange={(e) => save.mutate({ ...current, sms_enabled: e.target.checked })}
        />
        SMS (to your registered phone)
      </label>
      <p className="text-xs text-slate-500">In-app alerts are always on.</p>
      {save.isError && (
        <p role="alert" className="text-sm text-red-700">
          {getErrorMessage(save.error)}
        </p>
      )}
    </div>
  );
}
