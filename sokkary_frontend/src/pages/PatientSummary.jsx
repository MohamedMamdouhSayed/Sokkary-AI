import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { getPatientSummary } from "../api/client";
import { useLanguage } from "../context/LanguageContext";

export default function PatientSummary() {
  const { patientId } = useParams();
  const { t } = useLanguage();
  const [report, setReport] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    getPatientSummary(patientId).then((res) => setReport(res.data)).catch(() => setError(true));
  }, [patientId]);

  return (
    <div className="max-w-2xl mx-auto px-5 py-8">
      <Link to="/doctor" className="font-body text-sm text-brand-dark underline">← Back</Link>
      <h1 className="font-display font-bold text-2xl text-brand-darkest mt-4 mb-1">{t("platform.reportsTitle")}</h1>

      {error && <p className="font-body text-sm text-emergency-700 mt-4">This patient is not linked to your account.</p>}
      {!report && !error && <p className="font-body text-sm text-slate-400 mt-4">…</p>}

      {report && (
        <div className="mt-6 flex flex-col gap-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div className="bg-white rounded-2xl shadow-sm p-5">
              <p className="font-body text-xs font-semibold text-slate-400 uppercase tracking-wide mb-3">{t("platform.trendsTitle")}</p>
              {report.trends.reading_count > 0 ? (
                <div className="grid grid-cols-2 gap-3">
                  <Mini label={t("platform.average")} value={report.trends.average_mgdl} />
                  <Mini label={t("platform.inRange")} value={`${report.trends.in_range_pct}%`} />
                  <Mini label={t("platform.lows")} value={report.trends.low_count} />
                  <Mini label={t("platform.highs")} value={report.trends.high_count} />
                </div>
              ) : <p className="font-body text-sm text-slate-400">{t("platform.noData")}</p>}
            </div>
            <div className="bg-white rounded-2xl shadow-sm p-5">
              <p className="font-body text-xs font-semibold text-slate-400 uppercase tracking-wide mb-3">{t("platform.adherence")}</p>
              <p className="font-display font-bold text-3xl text-brand-dark">
                {report.adherence_pct != null ? `${report.adherence_pct}%` : "—"}
              </p>
            </div>
          </div>

          <div className="bg-white rounded-2xl shadow-sm p-5">
            <p className="font-body text-xs font-semibold text-slate-400 uppercase tracking-wide mb-3">{t("platform.escalations")}</p>
            <div className="flex gap-6">
              <div><span className="font-display font-bold text-xl text-emergency-700">{report.open_escalations}</span> <span className="font-body text-xs text-slate-400">{t("platform.openEscalations")}</span></div>
              <div><span className="font-display font-bold text-xl text-slate-700">{report.total_escalations}</span> <span className="font-body text-xs text-slate-400">{t("platform.totalEscalations")}</span></div>
            </div>
          </div>

          <div className="bg-white rounded-2xl shadow-sm p-5">
            <p className="font-body text-xs font-semibold text-slate-400 uppercase tracking-wide mb-3">{t("platform.patternsTitle")}</p>
            <div className="flex flex-col gap-2">
              {report.recent_patterns.map((p, i) => (
                <div key={i}>
                  <p className="font-body text-sm text-slate-700 font-medium">{p.title}</p>
                  <p className="font-body text-xs text-slate-500">{p.detail}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function Mini({ label, value }) {
  return (
    <div>
      <p className="font-body text-[11px] text-slate-400">{label}</p>
      <p className="font-display font-bold text-brand-darkest">{value}</p>
    </div>
  );
}
