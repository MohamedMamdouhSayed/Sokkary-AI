import { useEffect, useState } from "react";
import { getAdminAnalytics, getAuditLogs, getKBStats } from "../api/client";
import { useLanguage } from "../context/LanguageContext";
import { useAuth } from "../context/AuthContext";
import StatCard from "../components/StatCard";
import DashboardSkeleton from "../components/DashboardSkeleton";
import EmptyState from "../components/EmptyState";
import NotificationPanel from "../components/NotificationPanel";

export default function AdminDashboard() {
  const { t } = useLanguage();
  const { user } = useAuth();
  const [analytics, setAnalytics] = useState(null);
  const [kbStats, setKbStats] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      try {
        const [a, kb] = await Promise.all([getAdminAnalytics(), getKBStats()]);
        setAnalytics(a.data);
        setKbStats(kb.data);
        if (user?.role === "super_admin") {
          const logs = await getAuditLogs(10);
          setAuditLogs(logs.data);
        }
      } catch (err) {
        setError(err.response?.data?.detail || "Failed to load admin dashboard");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [user?.role]);

  if (loading) return <DashboardSkeleton rows={4} />;
  if (error) {
    return (
      <div className="max-w-3xl mx-auto px-5 py-8">
        <EmptyState icon="⚠️" title={t("admin.errorTitle")} body={error} />
      </div>
    );
  }

  const notifications = auditLogs.slice(0, 5).map((log) => ({
    id: log.id,
    title: log.action,
    body: `${log.user_email || "system"} · ${log.resource}`,
    severity: log.status_code >= 400 ? "concern" : "info",
    created_at: log.created_at,
  }));

  return (
    <div className="max-w-5xl mx-auto px-5 py-8">
      <h1 className="font-display font-bold text-2xl text-brand-darkest">{t("admin.title")}</h1>
      <p className="font-body text-sm text-slate-500 mt-1 mb-6">{t("admin.subtitle")}</p>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard label={t("admin.users")} value={analytics?.total_users} icon="👥" />
        <StatCard label={t("admin.patients")} value={analytics?.total_patients} icon="🩺" tone="allowed" />
        <StatCard label={t("admin.doctors")} value={analytics?.total_doctors} icon="👨‍⚕️" />
        <StatCard label={t("admin.caregivers")} value={analytics?.total_caregivers} icon="🤝" />
      </div>

      <div className="grid lg:grid-cols-2 gap-4 mb-6">
        <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5">
          <h2 className="font-display font-bold text-lg text-brand-dark mb-4">{t("admin.systemStats")}</h2>
          <div className="grid grid-cols-2 gap-3 font-body text-sm">
            <div className="p-3 rounded-lg bg-brand-lightest">
              <p className="text-slate-500 text-xs">{t("admin.messages")}</p>
              <p className="font-semibold text-brand-darkest">{analytics?.total_messages ?? 0}</p>
            </div>
            <div className="p-3 rounded-lg bg-brand-lightest">
              <p className="text-slate-500 text-xs">{t("admin.escalations")}</p>
              <p className="font-semibold text-brand-darkest">{analytics?.open_escalations ?? 0} open</p>
            </div>
            <div className="p-3 rounded-lg bg-brand-lightest">
              <p className="text-slate-500 text-xs">{t("admin.confidence")}</p>
              <p className="font-semibold text-brand-darkest">{analytics?.high_confidence_pct ?? 0}%</p>
            </div>
            <div className="p-3 rounded-lg bg-allowed-50">
              <p className="text-slate-500 text-xs">{t("admin.apiHealth")}</p>
              <p className="font-semibold text-allowed-700">{analytics?.system_status ?? "—"}</p>
            </div>
          </div>
        </section>

        <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5">
          <h2 className="font-display font-bold text-lg text-brand-dark mb-4">{t("admin.kbTitle")}</h2>
          {kbStats ? (
            <div className="font-body text-sm space-y-2">
              <p><span className="text-slate-500">{t("admin.chunks")}:</span> {kbStats.total_chunks}</p>
              <p><span className="text-slate-500">{t("admin.collection")}:</span> {kbStats.collection_name}</p>
              <p><span className="text-slate-500">{t("admin.embedder")}:</span> {kbStats.embedding_model}</p>
              <ul className="mt-3 space-y-1">
                {kbStats.documents?.map((d) => (
                  <li key={d.name} className="text-xs text-slate-600 truncate">📄 {d.name}</li>
                ))}
              </ul>
            </div>
          ) : (
            <EmptyState title={t("admin.noKb")} />
          )}
        </section>
      </div>

      {user?.role === "super_admin" && (
        <NotificationPanel
          title={t("admin.recentActivity")}
          notifications={notifications}
          emptyText={t("admin.noActivity")}
        />
      )}
    </div>
  );
}
