import { Link } from "react-router-dom";

import { formatDate } from "../../../lib/format";
import { formatPhone } from "../../../lib/phone";
import type { Customer } from "../types";
import { KycBadge } from "./KycBadge";

export function CustomersTable({ customers }: { customers: Customer[] }) {
  return (
    <div className="overflow-x-auto rounded-xl bg-white shadow">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 text-slate-500">
          <tr>
            <th className="px-4 py-3 font-medium">Name</th>
            <th className="px-4 py-3 font-medium">National ID</th>
            <th className="px-4 py-3 font-medium">Phone</th>
            <th className="px-4 py-3 font-medium">Identity (KYC)</th>
            <th className="px-4 py-3 font-medium">Registered</th>
            <th className="px-4 py-3 font-medium"></th>
          </tr>
        </thead>

        <tbody>
          {customers.map((customer) => (
            <tr
              key={customer.id}
              className="border-b border-slate-100 last:border-0"
            >
              <td className="px-4 py-3 font-medium">
                {customer.first_name} {customer.last_name}
              </td>

              <td className="px-4 py-3 font-mono">
                {customer.national_id}
              </td>

              <td className="px-4 py-3">
                {formatPhone(customer.phone)}
              </td>

              <td className="px-4 py-3">
                <KycBadge status={customer.kyc_status} />
              </td>

              <td className="px-4 py-3 text-slate-600">
                {formatDate(customer.created_at)}
              </td>

              <td className="px-4 py-3">
                <Link
                  to={`/customers/${customer.id}`}
                  className="text-blue-600 hover:underline"
                >
                  View
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
