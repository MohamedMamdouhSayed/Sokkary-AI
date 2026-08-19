import { useEffect, useState } from "react";
import { getPatterns } from "../api/client";
import { useLanguage } from "../context/LanguageContext";

const SEVERITY_STYLE = {
  info: "border-brand text-brand-dark",
  notice: "border-caution-400 text-caution-700",
  concern: "border-emergency-400 text-emergency-700",
};

export default function Patterns() {
  const { t } = useLanguage();
  const [insights, setInsights] = useState(null);

  useEffect(() => {
    getPatterns().then((res) => setInsights(res.data.insights));
  }, []);

  return (
    <div className="max-w-2xl mx-auto px-5 py-8">
      <h1 className="font-display font-bold text-2xl text-brand-darkest">{t("platform.patternsTitle")}</h1>
      <p className="font-body text-sm text-slate-500 mt-1 mb-6">{t("platform.patternsSubtitle")}</p>

      {!insights && <p className="font-body text-sm text-slate-400">…</p>}

      <div className="flex flex-col gap-3">
        {insights?.map((i, idx) => (
          <div key={idx} className={`bg-white rounded-xl shadow-sm p-4 border-s-4 ${SEVERITY_STYLE[i.severity]}`}>
            <p className="font-body font-medium text-slate-800">{i.title}</p>
            <p className="font-body text-sm text-slate-500 mt-1">{i.detail}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
