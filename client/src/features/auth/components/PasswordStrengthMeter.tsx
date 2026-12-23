import { checkPassword, passwordStrength, type Strength } from "../../../lib/password";

const BAR: Record<Strength, { width: string; color: string; label: string }> = {
  empty: { width: "w-0", color: "bg-slate-300", label: "" },
  weak: { width: "w-1/3", color: "bg-red-500", label: "Too weak" },
  good: { width: "w-2/3", color: "bg-amber-500", label: "Good" },
  strong: { width: "w-full", color: "bg-green-600", label: "Strong" },
};

export function PasswordStrengthMeter({ password }: { password: string }) {
  const strength = passwordStrength(password);
  const bar = BAR[strength];

  return (
    <div className="mt-2 space-y-2">
      <div className="h-1.5 w-full rounded bg-slate-200">
        <div className={`h-1.5 rounded transition-all ${bar.width} ${bar.color}`} />
      </div>
      {bar.label && <p className="text-xs font-medium text-slate-600">{bar.label}</p>}
      <ul className="space-y-0.5 text-xs">
        {checkPassword(password).map((check) => (
          <li key={check.label} className={check.ok ? "text-green-700" : "text-slate-500"}>
            {check.ok ? "✓" : "•"} {check.label}
          </li>
        ))}
      </ul>
    </div>
  );
}
