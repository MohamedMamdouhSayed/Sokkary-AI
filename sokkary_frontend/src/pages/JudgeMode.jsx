import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { getTrace } from "../api/client";
import { useLanguage } from "../context/LanguageContext";

export default function JudgeMode() {
  const { messageId } = useParams();
  const { t } = useLanguage();
  const [trace, setTrace] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    getTrace(messageId).then((res) => setTrace(res.data)).catch(() => setError(true));
  }, [messageId]);

  return (
    <div className="max-w-2xl mx-auto px-5 py-8">
      <Link to="/chat" className="font-body text-sm text-brand-dark underline">{t("judge.back")}</Link>
      <h1 className="font-display font-bold text-2xl text-brand-darkest mt-4 mb-1">{t("judge.title")}</h1>
      <p className="font-body text-sm text-slate-500 mb-6">{t("judge.subtitleBody")}</p>

      {error && <p className="font-body text-sm text-emergency-700">{t("judge.noTrace")}</p>}
      {!trace && !error && <p className="font-body text-sm text-slate-400">…</p>}

      {trace && (
        <div className="relative flex flex-col gap-0">
          {trace.steps.map((step, i) => (
            <div key={i} className="flex gap-4">
              <div className="flex flex-col items-center">
                <div className="w-3 h-3 rounded-full bg-brand-dark shrink-0 mt-1.5" />
                {i < trace.steps.length - 1 && <div className="w-px flex-1 bg-brand-light" />}
              </div>
              <div className="pb-6 flex-1">
                <p className="font-body font-medium text-brand-darkest text-sm">{step.stage}</p>
                <p className="font-mono text-xs text-slate-500 mt-1 bg-brand-lightest rounded-lg p-2.5 break-words">
                  {step.detail}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
