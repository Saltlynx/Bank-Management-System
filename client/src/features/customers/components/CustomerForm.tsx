import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";

import { getErrorMessage } from "../../../lib/errors";
import { utcDate } from "../../../lib/format";
import { normalizePhone } from "../../../lib/phone";
import { createCustomer } from "../api";

const EMPTY = {
  first_name: "",
  last_name: "",
  date_of_birth: "",
  national_id: "",
  phone: "",
  address: "",
};

type FormState = typeof EMPTY;

const FIELDS: {
  name: keyof FormState;
  label: string;
  type?: string;
  hint?: string;
}[] = [
  { name: "first_name", label: "First name" },
  { name: "last_name", label: "Last name" },
  { name: "date_of_birth", label: "Date of birth", type: "date" },
  {
    name: "national_id",
    label: "National ID",
    hint: "At least 5 characters",
  },
  {
    name: "phone",
    label: "Phone",
    type: "tel",
    hint: "Ethiopian mobile, for example 0911223344",
  },
  { name: "address", label: "Address" },
];

function isAdult(dateOfBirth: string): boolean {
  const [year, month, day] = dateOfBirth.split("-").map(Number);

  const today = new Date();

  let age = today.getFullYear() - year;

  const hadBirthday =
    today.getMonth() + 1 > month ||
    (today.getMonth() + 1 === month && today.getDate() >= day);

  if (!hadBirthday) {
    age -= 1;
  }

  return age >= 18;
}

function validate(form: FormState): string | null {
  if (
    !form.first_name.trim() ||
    !form.last_name.trim() ||
    !form.address.trim()
  ) {
    return "Fill in every field.";
  }

  if (!form.date_of_birth) {
    return "Choose the date of birth.";
  }

  if (!isAdult(form.date_of_birth)) {
    return "The customer must be at least 18 years old.";
  }

  if (form.national_id.trim().length < 5) {
    return "The national ID needs at least 5 characters.";
  }

  if (normalizePhone(form.phone) === null) {
    return "Enter an Ethiopian mobile number, for example 0911223344.";
  }

  return null;
}

const inputClass =
  "mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none";

export function CustomerForm() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [form, setForm] = useState<FormState>(EMPTY);
  const [formError, setFormError] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: createCustomer,
    onSuccess: async (customer) => {
      await queryClient.invalidateQueries({ queryKey: ["customers"] });
      navigate(`/customers/${customer.id}`);
    },
  });

  function handleSubmit(event: FormEvent) {
    event.preventDefault();

    const problem = validate(form);
    setFormError(problem);

    if (problem) {
      return;
    }

    mutation.mutate({
      first_name: form.first_name.trim(),
      last_name: form.last_name.trim(),
      date_of_birth: form.date_of_birth,
      national_id: form.national_id.trim(),
      phone: normalizePhone(form.phone) ?? form.phone.trim(),
      address: form.address.trim(),
    });
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="max-w-md space-y-4 rounded-xl bg-white p-6 shadow"
    >
      {FIELDS.map((field) => (
        <div key={field.name}>
          <label
            htmlFor={field.name}
            className="block text-sm font-medium text-slate-700"
          >
            {field.label}
          </label>

          <input
            id={field.name}
            type={field.type ?? "text"}
            max={field.type === "date" ? utcDate(0) : undefined}
            autoComplete="off"
            required
            value={form[field.name]}
            onChange={(e) =>
              setForm({ ...form, [field.name]: e.target.value })
            }
            className={inputClass}
          />

          {field.hint && (
            <p className="mt-1 text-xs text-slate-500">{field.hint}</p>
          )}
        </div>
      ))}

      {(formError || mutation.isError) && (
        <p
          role="alert"
          className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"
        >
          {formError ?? getErrorMessage(mutation.error)}
        </p>
      )}

      <button
        type="submit"
        disabled={mutation.isPending}
        className="w-full rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-60"
      >
        {mutation.isPending ? "Registering..." : "Register customer"}
      </button>
    </form>
  );
}
