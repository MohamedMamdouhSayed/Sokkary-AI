import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { upsertProfile } from "../api/client";
import { useLanguage } from "../context/LanguageContext";
import Logo from "../components/Logo";

const STEPS = ["welcome", "diabetes_type", "age_group", "treatment_type", "language", "ready"];

export default function Onboarding() {
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({ diabetes_type: "", age_group: "", treatment_type: "", preferred_language: "English" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { t, lang, setLang } = useLanguage();
  const navigate = useNavigate();

  function choose(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
    setTimeout(() => setStep((s) => s + 1), 150);
  }

  async function finish() {
    setBusy(true);
    setError("");
    try {
      await upsertProfile({
        diabetes_type: form.diabetes_type,
        age_group: form.age_group,
        treatment_type: form.treatment_type,
        preferred_language: lang === "ar" ? "Egyptian_Arabic" : "English",
      });
      navigate("/home");
    } catch {
      setError("Something went wrong, please try again");
    } finally {
      setBusy(false);
    }
  }

  const stepKey = STEPS[step];

  return (
    <div className="min-h-screen bg-brand-lightest flex flex-col items-center justify-center px-6">
      <div className="w-full max-w-md">
        <div className="flex justify-center mb-8">
          <Logo size={48} withText={false} />
        </div>

        {/* progress dots */}
        <div className="flex justify-center gap-1.5 mb-8">
          {STEPS.map((_, i) => (
            <span
              key={i}
              className={`h-1.5 rounded-full transition-all ${
                i === step ? "w-6 bg-brand-dark" : i < step ? "w-1.5 bg-brand" : "w-1.5 bg-brand-light"
              }`}
            />
          ))}
        </div>

        <div className="bg-white rounded-2xl shadow-sm p-8 text-center">
          {stepKey === "welcome" && (
            <>
              <h1 className="font-display font-bold text-2xl text-brand-darkest mb-3">{t("onboarding.welcomeTitle")}</h1>
              <p className="font-body text-slate-500 mb-8">{t("onboarding.welcomeBody")}</p>
              <button onClick={() => setStep(1)} className="w-full bg-brand-dark text-white font-body py-3 rounded-xl font-medium hover:bg-brand-darkest">
                {t("onboarding.continueBtn")}
              </button>
            </>
          )}

          {stepKey === "diabetes_type" && (
            <StepChoice
              title={t("onboarding.diabetesTypeQ")}
              options={[{ value: "Type_1", label: t("onboarding.type1") }, { value: "Type_2", label: t("onboarding.type2") }]}
              onChoose={(v) => choose("diabetes_type", v)}
            />
          )}

          {stepKey === "age_group" && (
            <StepChoice
              title={t("onboarding.ageGroupQ")}
              options={[{ value: "Pediatric", label: t("onboarding.pediatric") }, { value: "Adult", label: t("onboarding.adult") }]}
              onChoose={(v) => choose("age_group", v)}
            />
          )}

          {stepKey === "treatment_type" && (
            <StepChoice
              title={t("onboarding.treatmentQ")}
              options={[
                { value: "Insulin", label: t("onboarding.insulin") },
                { value: "Oral_Medication", label: t("onboarding.oral") },
                { value: "Other", label: t("onboarding.other") },
              ]}
              onChoose={(v) => choose("treatment_type", v)}
            />
          )}

          {stepKey === "language" && (
            <StepChoice
              title={t("onboarding.languageQ")}
              options={[{ value: "en", label: "English" }, { value: "ar", label: "العربية" }]}
              onChoose={(v) => { setLang(v); setStep((s) => s + 1); }}
            />
          )}

          {stepKey === "ready" && (
            <>
              <h1 className="font-display font-bold text-2xl text-brand-darkest mb-3">{t("onboarding.readyTitle")}</h1>
              <p className="font-body text-slate-500 mb-8">{t("onboarding.readyBody")}</p>
              {error && <p className="text-emergency-700 text-sm font-body mb-4">{error}</p>}
              <button
                onClick={finish}
                disabled={busy}
                className="w-full bg-gradient-to-r from-brand-dark to-brand text-white font-body py-3 rounded-xl font-medium hover:opacity-90 disabled:opacity-60"
              >
                {busy ? "..." : t("onboarding.enter")}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function StepChoice({ title, options, onChoose }) {
  return (
    <>
      <h2 className="font-display font-bold text-lg text-brand-darkest mb-6">{title}</h2>
      <div className="flex flex-col gap-3">
        {options.map((opt) => (
          <button
            key={opt.value}
            onClick={() => onChoose(opt.value)}
            className="font-body text-start px-5 py-3.5 rounded-xl border border-brand-light hover:border-brand hover:bg-brand-lightest transition-colors text-slate-700"
          >
            {opt.label}
          </button>
        ))}
      </div>
    </>
  );
}
