import { CashForm } from "../components/CashForm";

export default function CashPage() {
  return (
    <section>
      <h1 className="text-2xl font-bold text-slate-800">Deposit and withdraw</h1>
      <p className="mb-6 mt-1 text-sm text-slate-500">
        Cash operations for staff. Find the customer's account by its 12-digit number.
      </p>
      <CashForm />
    </section>
  );
}
