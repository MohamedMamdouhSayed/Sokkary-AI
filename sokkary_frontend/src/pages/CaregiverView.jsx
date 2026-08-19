import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getCaregiverDashboard } from "../api/client";
import { useLanguage } from "../context/LanguageContext";
import StatCard from "../components/StatCard";
import DashboardSkeleton from "../components/DashboardSkeleton";
import EmptyState from "../components/EmptyState";
import NotificationPanel from "../components/NotificationPanel";

export default function CaregiverView() {
  const { t } = useLanguage();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getCaregiverDashboard()
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail || "Failed to load dashboard"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <DashboardSkeleton rows={3} />;
  if (error) {
    return (
      <div className="max-w-3xl mx-auto px-5 py-8">
        <EmptyState icon="⚠️" title={t("dashboard.errorTitle")} body={error} />
      </div>
    );
  }

  const totalAlerts = data?.alerts?.filter((a) => a.status === "open").length ?? 0;

  return (
    <div className="max-w-5xl mx-auto px-5 py-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="font-display font-bold text-2xl text-brand-darkest">{t("caregiver.title")}</h1>
          <p className="font-body text-sm text-slate-500 mt-1">{t("caregiver.subtitleBody")}</p>
        </div>
        <Link
          to="/simple-chat"
          className="inline-flex items-center justify-center font-body text-sm bg-brand-dark text-white px-4 py-2.5 rounded-lg hover:bg-brand-darkest"
        >
          {t("caregiver.aiAssistant")} →
        </Link>
      </div>

      <div className="grid sm:grid-cols-3 gap-4 mb-6">
        <StatCard label={t("caregiver.assignedPatients")} value={data?.assigned_patients?.length ?? 0} icon="👥" />
        <StatCard label={t("caregiver.activeAlerts")} value={totalAlerts} icon="🚨" tone={totalAlerts ? "emergency" : "allowed"} />
        <StatCard
          label={t("caregiver.reminders")}
          value={data?.assigned_patients?.reduce((n, p) => n + (p.active_reminders || 0), 0) ?? 0}
          icon="💊"
        />
      </div>

      <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5 mb-6">
        <h2 className="font-display font-bold text-lg text-brand-dark mb-3">{t("caregiver.patientStatus")}</h2>
        {!data?.assigned_patients?.length ? (
          <EmptyState title={t("caregiver.noPatients")} body={t("caregiver.noPatientsBody")} />
        ) : (
          <div className="grid sm:grid-cols-2 gap-3">
            {data.assigned_patients.map((p) => (
              <div key={p.patient_id} className="border border-brand-light rounded-xl p-4">
                <p className="font-body font-medium text-brand-darkest">{p.full_name}</p>
                <p className="font-body text-xs text-slate-400 mt-0.5">{p.diabetes_type} · {p.permission_level}</p>
                <div className="flex gap-4 mt-3 font-body text-xs text-slate-600">
                  <span>{t("caregiver.latestGlucose")}: {p.latest_glucose != null ? `${p.latest_glucose} mg/dL` : "—"}</span>
                  <span>{t("caregiver.alerts")}: {p.open_alerts}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5 mb-6">
        <h2 className="font-display font-bold text-lg text-brand-dark mb-3">{t("caregiver.alertsTitle")}</h2>
        {!data?.alerts?.length ? (
          <EmptyState icon="✅" title={t("caregiver.empty")} />
        ) : (
          <div className="flex flex-col gap-2">
            {data.alerts.map((e) => (
              <div key={e.id} className="border-s-4 border-emergency-400 bg-emergency-50 rounded-xl px-4 py-3">
                <p className="font-body text-sm text-emergency-700 font-medium">Emergency</p>
                <p className="font-body text-xs text-slate-500 mt-1">{new Date(e.created_at).toLocaleString()}</p>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5 mb-6">
        <h2 className="font-display font-bold text-lg text-brand-dark mb-2">{t("caregiver.notes")}</h2>
        <p className="font-body text-sm text-slate-500">{t("caregiver.notesBody")}</p>
      </section>

      <NotificationPanel
        title={t("dashboard.notifications")}
        notifications={data?.notifications}
        emptyText={t("dashboard.noNotifications")}
      />
    </div>
  );
}
