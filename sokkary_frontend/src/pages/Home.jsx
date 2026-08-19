import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { getPatientDashboard } from "../api/client";
import StatCard from "../components/StatCard";
import DashboardSkeleton from "../components/DashboardSkeleton";
import EmptyState from "../components/EmptyState";
import NotificationPanel from "../components/NotificationPanel";

const DIABETES_LABEL = { Type_1: "Type 1 Diabetes", Type_2: "Type 2 Diabetes" };
const TREATMENT_LABEL = { Insulin: "Insulin", Oral_Medication: "Oral Medication", Other: "Other" };

export default function Home() {
  const { user } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getPatientDashboard()
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail || "Failed to load dashboard"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <DashboardSkeleton />;
  if (error) {
    return (
      <div className="max-w-3xl mx-auto px-5 py-8">
        <EmptyState icon="⚠️" title={t("dashboard.errorTitle")} body={error} />
      </div>
    );
  }

  const profile = data?.profile;
  const trends = data?.health_overview;

  return (
    <div className="max-w-5xl mx-auto px-5 py-8">
      <div className="mb-6">
        <h1 className="font-display font-bold text-2xl text-brand-darkest">
          {t("home.goodMorning")}, {user?.full_name?.split(" ")[0]} 👋
        </h1>
        <p className="font-body text-slate-500 mt-1">{t("home.howCanHelp")}</p>
      </div>

      <Link
        to="/chat"
        className="block mb-6 bg-gradient-to-br from-brand-dark to-brand rounded-2xl p-6 text-white hover:opacity-95 transition-opacity shadow-md"
      >
        <p className="font-display font-bold text-lg">{t("home.askCard")}</p>
        <p className="font-body text-brand-light text-sm mt-1">{t("home.askCardBody")}</p>
        <p className="font-body text-sm mt-4 font-medium">{t("home.askCardCta")}</p>
      </Link>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard
          label={t("dashboard.avgGlucose")}
          value={trends?.average_mgdl != null ? `${trends.average_mgdl} mg/dL` : "—"}
          sub={trends?.reading_count ? `${trends.reading_count} readings` : t("dashboard.noReadings")}
          icon="🩸"
        />
        <StatCard
          label={t("dashboard.inRange")}
          value={trends?.in_range_pct != null ? `${trends.in_range_pct}%` : "—"}
          icon="📈"
          tone="allowed"
        />
        <StatCard
          label={t("dashboard.adherence")}
          value={data?.adherence_pct != null ? `${data.adherence_pct}%` : "—"}
          icon="💊"
        />
        <StatCard
          label={t("dashboard.openCases")}
          value={data?.open_escalations ?? 0}
          icon="🔔"
          tone={data?.open_escalations > 0 ? "caution" : "brand"}
        />
      </div>

      <div className="grid lg:grid-cols-2 gap-4 mb-6">
        <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5">
          <h2 className="font-display font-bold text-lg text-brand-dark mb-3">{t("dashboard.medicalSummary")}</h2>
          {profile ? (
            <div className="font-body text-sm space-y-1 text-slate-700">
              <p>{DIABETES_LABEL[profile.diabetes_type] || profile.diabetes_type}</p>
              <p>{profile.age_group}</p>
              <p>{TREATMENT_LABEL[profile.treatment_type] || profile.treatment_type}</p>
              <Link to="/profile" className="inline-block text-brand-dark text-xs mt-3 underline">
                {t("home.viewProfile")}
              </Link>
            </div>
          ) : (
            <EmptyState title={t("dashboard.noProfile")} body={t("dashboard.completeOnboarding")} />
          )}
        </section>

        <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-display font-bold text-lg text-brand-dark">{t("dashboard.medications")}</h2>
            <Link to="/reminders" className="font-body text-xs text-brand-dark underline">{t("dashboard.viewAll")}</Link>
          </div>
          {data?.medication_reminders?.length ? (
            <ul className="space-y-2">
              {data.medication_reminders.slice(0, 4).map((r) => (
                <li key={r.id} className="flex items-center justify-between font-body text-sm py-2 border-b border-brand-lightest last:border-0">
                  <span>{r.title}</span>
                  <span className={`text-xs ${r.completed_today ? "text-allowed-700" : "text-slate-400"}`}>
                    {r.time_of_day} · {r.completed_today ? t("platform.doneToday") : t("platform.markDone")}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState icon="💊" title={t("dashboard.noMedications")} body={t("dashboard.addReminderHint")} />
          )}
        </section>

        <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-display font-bold text-lg text-brand-dark">{t("dashboard.appointments")}</h2>
            <Link to="/reminders" className="font-body text-xs text-brand-dark underline">{t("dashboard.viewAll")}</Link>
          </div>
          {data?.upcoming_appointments?.length ? (
            <ul className="space-y-2">
              {data.upcoming_appointments.map((r) => (
                <li key={r.id} className="font-body text-sm py-2 border-b border-brand-lightest last:border-0">
                  <p className="font-medium text-brand-darkest">{r.title}</p>
                  <p className="text-xs text-slate-400">{r.time_of_day}</p>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState icon="📅" title={t("dashboard.noAppointments")} />
          )}
        </section>

        <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-display font-bold text-lg text-brand-dark">{t("dashboard.conversations")}</h2>
            <button type="button" onClick={() => navigate("/chat")} className="font-body text-xs text-brand-dark underline">
              {t("dashboard.newChat")}
            </button>
          </div>
          {data?.latest_conversations?.length ? (
            <ul className="space-y-2">
              {data.latest_conversations.map((c) => (
                <li key={c.id}>
                  <button
                    type="button"
                    onClick={() => navigate(`/chat/${c.id}`)}
                    className="w-full text-start font-body text-sm py-2 px-2 rounded-lg hover:bg-brand-lightest truncate"
                  >
                    {c.title || "…"}
                    <span className="block text-xs text-slate-400">{c.message_count} messages</span>
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState icon="💬" title={t("dashboard.noChats")} body={t("home.askCardBody")} />
          )}
        </section>
      </div>

      <NotificationPanel
        title={t("dashboard.notifications")}
        notifications={data?.notifications}
        emptyText={t("dashboard.noNotifications")}
      />
    </div>
  );
}
