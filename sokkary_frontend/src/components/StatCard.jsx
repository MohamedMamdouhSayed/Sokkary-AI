export default function StatCard({ label, value, sub, icon, tone = "brand" }) {
  const tones = {
    brand: "bg-brand-lightest text-brand-dark border-brand-light",
    allowed: "bg-allowed-50 text-allowed-700 border-allowed-400/30",
    caution: "bg-caution-50 text-caution-700 border-caution-400/30",
    emergency: "bg-emergency-50 text-emergency-700 border-emergency-400/30",
  };
  return (
    <div className={`rounded-xl border p-4 shadow-sm bg-white ${tones[tone] || tones.brand}`}>
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="font-body text-xs text-slate-500 uppercase tracking-wide">{label}</p>
          <p className="font-display font-bold text-2xl mt-1 text-brand-darkest">{value ?? "—"}</p>
          {sub && <p className="font-body text-xs text-slate-500 mt-1">{sub}</p>}
        </div>
        {icon && <span className="text-2xl opacity-80" aria-hidden="true">{icon}</span>}
      </div>
    </div>
  );
}
