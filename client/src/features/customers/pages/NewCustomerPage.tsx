import { Link } from "react-router-dom";

import { CustomerForm } from "../components/CustomerForm";

export default function NewCustomerPage() {
  return (
    <section>
      <Link to="/customers" className="text-sm text-blue-600 hover:underline">
        Back to customers
      </Link>
      <h1 className="mb-6 mt-2 text-2xl font-bold text-slate-800">Register a customer</h1>
      <CustomerForm />
    </section>
  );
}
