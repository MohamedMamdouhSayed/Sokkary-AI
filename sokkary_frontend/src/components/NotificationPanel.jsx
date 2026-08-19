const SEVERITY_STYLES = {
  info: "border-s-brand bg-brand-lightest",
  notice: "border-s-caution-400 bg-caution-50",
  concern: "border-s-caution-400 bg-caution-50",
  emergency: "border-s-emergency-400 bg-emergency-50",
};

export default function NotificationPanel({ title, notifications, emptyText }) {
  return (
    <section className="bg-white rounded-xl border border-brand-light shadow-sm p-5">
      <h2 className="font-display font-bold text-lg text-brand-dark mb-4">{title}</h2>
      {(!notifications || notifications.length === 0) ? (
        <p className="font-body text-sm text-slate-400">{emptyText}</p>
      ) : (
        <div className="flex flex-col gap-2">
          {notifications.map((n) => (
            <div
              key={n.id}
              className={`border-s-4 rounded-lg px-4 py-3 ${SEVERITY_STYLES[n.severity] || SEVERITY_STYLES.info}`}
            >
              <p className="font-body text-sm font-medium text-brand-darkest">{n.title}</p>
              <p className="font-body text-xs text-slate-500 mt-0.5">{n.body}</p>
              <p className="font-body text-[11px] text-slate-400 mt-1">
                {new Date(n.created_at).toLocaleString()}
              </p>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
