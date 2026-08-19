import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getDoctorDashboard, markEscalationReviewed } from "../api/client";
import { useLanguage } from "../context/LanguageContext";
import StatCard from "../components/StatCard";
import DashboardSkeleton from "../components/DashboardSkeleton";
import EmptyState from "../components/EmptyState";
import NotificationPanel from "../components/NotificationPanel";

const REASON_LABEL = { Emergency: "Emergency", Dosage: "Dosage question" };

export default function DoctorDashboard() {
  const { t } = useLanguage();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    try {
      const res = await getDoctorDashboard();
      setData(res.data);
      setError("");
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  async function handleReview(id) {
    await markEscalationReviewed(id);
    load();
  }

  if (loading) return <DashboardSkeleton rows={3} />;
  if (error) {
    return (
      <div className="max-w-3xl mx-auto px-5 py-8">
        <EmptyState icon="⚠️" title={t("dashboard.errorTitle")} body={error} />
      </div>
    );
  }

  const stats = data?.stats;

  return (
    <div className="max-w-5xl mx-auto px-5 py-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="font-display font-bold text-2xl text-brand-darkest">{t("doctor.title")}</h1>
          <p className="font-body text-sm text-slate-500 mt-1">{t("doctor.readonly")}</p>
        </div>
        <Link
          to="/simple-chat"
          className="inline-flex items-center justify-center font-body text-sm bg-brand-dark text-white px-4 py-2.5 rounded-lg hover:bg-brand-darkest"
        >
          {t("doctor.aiAssistant")} →
        </Link>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard label={t("doctor.totalPatients")} value={stats?.total_patients ?? 0} icon="👥" />
        <StatCard label={t("doctor.openEscalations")} value={stats?.open_escalations ?? 0} icon="🔔" tone="caution" />
        <StatCard label={t("doctor.reviewed")} value={stats?.reviewed_escalations ?? 0} icon="✓" tone="allowed" />
        <StatCard label={t("doctor.todayCases")} value={stats?.today_escalations ?? 0} icon="📅" />
      </div>

      <div className="grid lg:grid-cols-2 gap-4 mb-6">
        <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5">
          <h2 className="font-display font-bold text-lg text-brand-dark mb-3">{t("doctor.linkedPatients")}</h2>
          {!data?.patients?.length ? (
            <EmptyState title={t("doctor.noPatients")} />
          ) : (
            <div className="flex flex-col gap-2">
              {data.patients.map((p) => (
                <Link
                  to={`/doctor/patients/${p.patient_id}`}
                  key={p.patient_id}
                  className="rounded-xl px-4 py-3 flex items-center justify-between border border-brand-light hover:shadow-md transition-shadow"
                >
                  <div>
                    <p className="font-body text-slate-800">{p.full_name}</p>
                    <p className="font-body text-xs text-slate-400">{p.diabetes_type}</p>
                  </div>
                  {p.open_escalations > 0 && (
                    <span className="font-body text-xs bg-emergency-50 text-emergency-700 rounded-full px-2.5 py-1">
                      {t("doctor.openCases")(p.open_escalations)}
                    </span>
                  )}
                </Link>
              ))}
            </div>
          )}
        </section>

        <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5">
          <h2 className="font-display font-bold text-lg text-brand-dark mb-3">{t("doctor.quickActions")}</h2>
          <div className="grid grid-cols-2 gap-2 font-body text-sm">
            <Link to="/doctor" className="p-3 rounded-lg bg-brand-lightest text-brand-dark hover:bg-brand-light text-center">
              {t("doctor.viewEscalations")}
            </Link>
            <Link to="/simple-chat" className="p-3 rounded-lg bg-brand-lightest text-brand-dark hover:bg-brand-light text-center">
              {t("doctor.aiAssistant")}
            </Link>
          </div>
        </section>
      </div>

      <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5 mb-6">
        <h2 className="font-display font-bold text-lg text-brand-dark mb-3">{t("doctor.escalations")}</h2>
        {!data?.recent_escalations?.length ? (
          <EmptyState title={t("doctor.noEscalations")} />
        ) : (
          <div className="flex flex-col gap-2">
            {data.recent_escalations.map((e) => (
              <div
                key={e.id}
                className={`border-s-4 ${e.status === "open" ? "border-caution-400" : "border-allowed-400"} bg-brand-lightest rounded-xl px-4 py-3 flex items-center justify-between`}
              >
                <div>
                  <p className="font-body text-sm text-slate-800">{REASON_LABEL[e.reason] || e.reason}</p>
                  <p className="font-body text-xs text-slate-400">{new Date(e.created_at).toLocaleString()}</p>
                </div>
                {e.status === "open" ? (
                  <button
                    type="button"
                    onClick={() => handleReview(e.id)}
                    className="font-body text-xs bg-brand-dark text-white px-3 py-1.5 rounded-lg hover:bg-brand-darkest"
                  >
                    {t("doctor.markReviewed")}
                  </button>
                ) : (
                  <span className="font-body text-xs text-allowed-700">{t("doctor.reviewed")}</span>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      <NotificationPanel
        title={t("dashboard.notifications")}
        notifications={data?.notifications}
        emptyText={t("dashboard.noNotifications")}
      />
    </div>
  );
}
