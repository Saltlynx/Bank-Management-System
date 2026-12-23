import { ChangePasswordForm } from "../components/ChangePasswordForm";

export default function SecurityCenterPage() {
  return (
    <section>
      <h1 className="text-2xl font-bold text-slate-800">Security</h1>
      <p className="mb-6 mt-1 text-sm text-slate-500">
        Keep your account safe. More options, such as your active sessions, arrive soon.
      </p>
      <ChangePasswordForm />
    </section>
  );
}
