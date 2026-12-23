import { TransferForm } from "../components/TransferForm";

export default function TransferPage() {
  return (
    <section>
      <h1 className="text-2xl font-bold text-slate-800">Transfer money</h1>
      <p className="mb-6 mt-1 text-sm text-slate-500">
        Send money to another account using its 12-digit account number.
      </p>
      <TransferForm />
    </section>
  );
}
