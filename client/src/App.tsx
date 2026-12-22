import { useQuery } from "@tanstack/react-query";
import axios from "axios";

type Health = {
  status: string;
  database: string;
};

export default function App() {
  const { data, isPending, isError } = useQuery({
    queryKey: ["health-db"],
    queryFn: async () =>
      (await axios.get<Health>("/health/db")).data,
  });

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50">
      <div className="rounded-xl bg-white p-8 shadow">
        <h1 className="text-2xl font-bold text-slate-800">
          Bank Management System
        </h1>

        <p className="mt-2 text-slate-600">
          API:{" "}
          {isPending && "checking..."}
          {isError && (
            <span className="text-red-600">
              not reachable
            </span>
          )}
          {data && (
            <span className="text-green-600">
              {data.database}
            </span>
          )}
        </p>
      </div>
    </main>
  );
}
