import { Link } from "react-router-dom";

import { Badge } from "../../../components/ui/Badge";
import { useAuth } from "../../auth/hooks";

export default function DashboardPage() {
  const { user } = useAuth();

  return (
    <section>
      <h1 className="text-2xl font-bold text-slate-800">Welcome, {user?.full_name}</h1>
      <p className="mt-2 flex items-center gap-2 text-slate-600">
        Signed in as <span className="font-medium">{user?.email}</span>
        {user && <Badge tone="blue">{user.role}</Badge>}
      </p>
      <Link
        to="/accounts"
        className="mt-6 inline-block rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700"
      >
        View accounts
      </Link>
    </section>
  );
}
