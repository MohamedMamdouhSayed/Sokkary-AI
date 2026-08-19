import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import Logo from "../components/Logo";

import { homeForRole } from "../utils/roles";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { loginUser } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    if (!email || !password) return setError(t("auth.email") + " / " + t("auth.password"));
    setBusy(true);
    try {
      const user = await loginUser(email, password);
      navigate(homeForRole(user.role));
    } catch (err) {
      setError(err.response?.data?.detail || "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-brand-lightest flex items-center justify-center px-4">
      <div className="w-full max-w-sm bg-white rounded-2xl shadow-sm p-8">
        <div className="flex justify-center mb-6">
          <Logo size={56} withText={false} />
        </div>
        <h1 className="font-display font-bold text-xl text-brand-darkest mb-6 text-center">
          {t("auth.welcomeBack")}
        </h1>
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div>
            <label className="font-body text-xs text-slate-500 mb-1 block">{t("auth.email")}</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full font-body border border-brand-light rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand"
            />
          </div>
          <div>
            <label className="font-body text-xs text-slate-500 mb-1 block">{t("auth.password")}</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full font-body border border-brand-light rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand"
            />
          </div>
          {error && <p className="text-emergency-700 text-sm font-body">{error}</p>}
          <button
            type="submit"
            disabled={busy}
            className="bg-gradient-to-r from-brand-dark to-brand text-white font-body py-2.5 rounded-lg hover:opacity-90 disabled:opacity-60 font-medium"
          >
            {busy ? "..." : t("auth.signIn")}
          </button>
        </form>
        <p className="text-center text-sm text-slate-500 font-body mt-4">
          {t("auth.noAccount")} <Link to="/register" className="text-brand-dark underline">{t("auth.createAccount")}</Link>
        </p>
      </div>
    </div>
  );
}
