import { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { getProfile, upsertProfile } from "../api/client";
import Logo from "../components/Logo";

const DIABETES_LABEL = { Type_1: "Type 1 Diabetes", Type_2: "Type 2 Diabetes" };
const TREATMENT_LABEL = { Insulin: "Insulin", Oral_Medication: "Oral Medication", Other: "Other" };

export default function Profile() {
  const { user } = useAuth();
  const { t, lang, setLang } = useLanguage();
  const [profile, setProfile] = useState(null);
  const [savingLang, setSavingLang] = useState(false);

  useEffect(() => {
    getProfile().then((res) => setProfile(res.data)).catch(() => {});
  }, []);

  async function handleLanguageChange(next) {
    setLang(next);
    if (!profile) return;
    setSavingLang(true);
    try {
      await upsertProfile({
        diabetes_type: profile.diabetes_type,
        age_group: profile.age_group,
        treatment_type: profile.treatment_type,
        preferred_language: next === "ar" ? "Egyptian_Arabic" : "English",
      });
    } finally {
      setSavingLang(false);
    }
  }

  return (
    <div className="max-w-md mx-auto px-5 py-8">
      <h1 className="font-display font-bold text-2xl text-brand-darkest mb-6">{t("profile.title")}</h1>

      <div className="bg-white rounded-2xl shadow-sm p-6 text-center mb-4">
        <div className="flex justify-center mb-3">
          <Logo size={64} withText={false} />
        </div>
        <p className="font-display font-bold text-lg text-slate-800">{user?.full_name}</p>

        {profile && (
          <dl className="font-body text-sm text-slate-600 mt-5 space-y-2 text-start">
            <div className="flex justify-between border-b border-brand-lightest pb-2">
              <dt className="text-slate-400">{t("profile.diabetesType")}</dt>
              <dd>{DIABETES_LABEL[profile.diabetes_type]}</dd>
            </div>
            <div className="flex justify-between border-b border-brand-lightest pb-2">
              <dt className="text-slate-400">{t("profile.ageGroup")}</dt>
              <dd>{profile.age_group}</dd>
            </div>
            <div className="flex justify-between border-b border-brand-lightest pb-2">
              <dt className="text-slate-400">{t("profile.treatment")}</dt>
              <dd>{TREATMENT_LABEL[profile.treatment_type]}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-400">{t("profile.language")}</dt>
              <dd>{lang === "ar" ? "العربية" : "English"}</dd>
            </div>
          </dl>
        )}
      </div>

      <div className="bg-white rounded-2xl shadow-sm p-6">
        <p className="font-body text-sm font-medium text-slate-700 mb-3">{t("profile.languageBtn")}</p>
        <div className="flex gap-2">
          {[{ v: "en", l: "English" }, { v: "ar", l: "العربية" }].map((opt) => (
            <button
              key={opt.v}
              onClick={() => handleLanguageChange(opt.v)}
              disabled={savingLang}
              className={`flex-1 font-body text-sm py-2.5 rounded-lg border transition-colors ${
                lang === opt.v ? "bg-brand-dark text-white border-brand-dark" : "border-brand-light text-brand-dark hover:bg-brand-lightest"
              }`}
            >
              {opt.l}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
