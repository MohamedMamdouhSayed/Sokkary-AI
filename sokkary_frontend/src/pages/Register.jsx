import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { register } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { homeForRole } from "../utils/roles";
import Logo from "../components/Logo";

export default function Register() {
  const [form, setForm] = useState({ full_name: "", email: "", password: "", role: "patient" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { loginUser } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const ROLES = [
    { value: "patient", label: t("auth.patient") },
    { value: "doctor", label: t("auth.doctor") },
    { value: "caregiver", label: t("auth.caregiver") },
  ];

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    if (!form.full_name || !form.email || !form.password) return setError("Please complete all fields");
    setBusy(true);
    try {
      await register(form);
      const user = await loginUser(form.email, form.password);
      navigate(user.role === "patient" ? "/onboarding" : homeForRole(user.role));
    } catch (err) {
      setError(err.response?.data?.detail || "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-brand-lightest flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-sm bg-white rounded-2xl shadow-sm p-8">
        <div className="flex justify-center mb-6">
          <Logo size={56} withText={false} />
        </div>
        <h1 className="font-display font-bold text-xl text-brand-darkest mb-6 text-center">
          {t("auth.createAccount")}
        </h1>
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <input
            placeholder={t("auth.fullName")}
            value={form.full_name}
            onChange={(e) => update("full_name", e.target.value)}
            className="font-body border border-brand-light rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand"
          />
          <input
            type="email"
            placeholder={t("auth.email")}
            value={form.email}
            onChange={(e) => update("email", e.target.value)}
            className="font-body border border-brand-light rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand"
          />
          <input
            type="password"
            placeholder={t("auth.password")}
            value={form.password}
            onChange={(e) => update("password", e.target.value)}
            className="font-body border border-brand-light rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand"
          />

          <div>
            <label className="font-body text-sm text-slate-600 mb-2 block">{t("auth.accountType")}</label>
            <select
              value={form.role}
              onChange={(e) => update("role", e.target.value)}
              className="w-full font-body border border-brand-light rounded-lg px-4 py-2.5 bg-white focus:outline-none focus:ring-2 focus:ring-brand"
            >
              {ROLES.map((r) => (
                <option key={r.value} value={r.value}>{r.label}</option>
              ))}
            </select>
          </div>

          {error && <p className="text-emergency-700 text-sm font-body">{error}</p>}
          <button
            type="submit"
            disabled={busy}
            className="bg-gradient-to-r from-brand-dark to-brand text-white font-body py-2.5 rounded-lg hover:opacity-90 disabled:opacity-60 font-medium"
          >
            {busy ? "..." : t("auth.createAccount")}
          </button>
        </form>
        <p className="text-center text-sm text-slate-500 font-body mt-4">
          {t("auth.haveAccount")} <Link to="/login" className="text-brand-dark underline">{t("auth.signIn")}</Link>
        </p>
      </div>
    </div>
  );
}
