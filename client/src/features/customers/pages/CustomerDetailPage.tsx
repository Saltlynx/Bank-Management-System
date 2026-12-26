import { Link, useParams } from "react-router-dom";

import { getErrorMessage } from "../../../lib/errors";
import { formatCalendarDate, formatDate } from "../../../lib/format";
import { formatPhone } from "../../../lib/phone";
import { AccountsTable } from "../../accounts/components/AccountsTable";
import { KycControl } from "../components/KycControl";
import { OpenAccountForm } from "../components/OpenAccountForm";
import { SendActivationButton } from "../components/SendActivationButton";
import { SubmitForVerificationButton } from "../components/SubmitForVerificationButton";
import { useCustomer, useCustomerAccounts } from "../hooks";

export default function CustomerDetailPage() {
  const { id = "" } = useParams();
  const customer = useCustomer(id);
  const accounts = useCustomerAccounts(id);

  if (customer.isPending) {
    return <p className="text-slate-600">Loading customer...</p>;
  }

  if (customer.isError) {
    return (
      <p
        role="alert"
        className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"
      >
        {getErrorMessage(customer.error)}
      </p>
    );
  }

  const c = customer.data;

  const details = [
    { label: "National ID", value: c.national_id },
    { label: "Date of birth", value: formatCalendarDate(c.date_of_birth) },
    { label: "Phone", value: formatPhone(c.phone) },
    { label: "Address", value: c.address },
    { label: "Email", value: c.email ?? "Not set" },
    { label: "Registered", value: formatDate(c.created_at) },
    { label: "Online login", value: c.user_id ? "Linked" : "None" },
  ];

  return (
    <section className="space-y-8">
      <div>
        <Link
          to="/customers"
          className="text-sm text-blue-600 hover:underline"
        >
          Back to customers
        </Link>

        <h1 className="mt-2 text-2xl font-bold text-slate-800">
          {c.first_name} {c.last_name}
        </h1>
      </div>

      <dl className="grid max-w-2xl gap-4 rounded-xl bg-white p-6 shadow sm:grid-cols-2">
        {details.map((item) => (
          <div key={item.label}>
            <dt className="text-sm text-slate-500">{item.label}</dt>
            <dd className="mt-0.5 font-medium text-slate-800">
              {item.value}
            </dd>
          </div>
        ))}
      </dl>

      <div>
        <h2 className="mb-2 text-lg font-semibold text-slate-800">
          Identity verification (KYC)
        </h2>

        <KycControl customer={c} />
        <SubmitForVerificationButton customer={c} />
      </div>

      <div className="space-y-4">
        <h2 className="text-lg font-semibold text-slate-800">Accounts</h2>

        {accounts.isPending && (
          <p className="text-slate-600">Loading accounts...</p>
        )}

        {accounts.isError && (
          <p role="alert" className="text-sm text-red-700">
            {getErrorMessage(accounts.error)}
          </p>
        )}

        {accounts.data && accounts.data.length === 0 && (
          <p className="text-slate-600">
            This customer has no accounts yet.
          </p>
        )}

        {accounts.data && accounts.data.length > 0 && (
          <AccountsTable accounts={accounts.data} />
        )}

        <OpenAccountForm
          customerId={c.id}
          verified={c.kyc_status === "verified"}
        />
      </div>

      <div className="space-y-2">
        <h2 className="text-lg font-semibold text-slate-800">
          Online banking
        </h2>

        <SendActivationButton customer={c} />
      </div>
    </section>
  );
}

