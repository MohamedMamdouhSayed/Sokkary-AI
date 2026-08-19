import { useEffect, useState } from "react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from "recharts";
import { getTrends } from "../api/client";
import { useLanguage } from "../context/LanguageContext";

const PERIODS = [{ v: 7, k: "days7" }, { v: 14, k: "days14" }, { v: 30, k: "days30" }];

export default function Trends() {
  const { t } = useLanguage();
  const [days, setDays] = useState(14);
  const [data, setData] = useState(null);

  useEffect(() => {
    getTrends(days).then((res) => setData(res.data));
  }, [days]);

  return (
    <div className="max-w-3xl mx-auto px-5 py-8">
      <div className="flex items-center justify-between mb-6">
        <h1 className="font-display font-bold text-2xl text-brand-darkest">{t("platform.trendsTitle")}</h1>
        <div className="flex gap-1 bg-white rounded-lg p-1 shadow-sm">
          {PERIODS.map((p) => (
            <button key={p.v} onClick={() => setDays(p.v)}
              className={`font-body text-xs px-3 py-1.5 rounded-md transition-colors ${
                days === p.v ? "bg-brand-dark text-white" : "text-slate-500 hover:bg-brand-lightest"
              }`}>
              {t(`platform.${p.k}`)}
            </button>
          ))}
        </div>
      </div>

      {data && data.reading_count === 0 && (
        <p className="font-body text-sm text-slate-400 bg-white rounded-xl p-6 text-center">{t("platform.noData")}</p>
      )}

      {data && data.reading_count > 0 && (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
            <StatCard label={t("platform.average")} value={`${data.average_mgdl}`} />
            <StatCard label={t("platform.inRange")} value={`${data.in_range_pct}%`} color="text-allowed-700" />
            <StatCard label={t("platform.lows")} value={data.low_count} color="text-emergency-700" />
            <StatCard label={t("platform.highs")} value={data.high_count} color="text-caution-700" />
          </div>

          <div className="bg-white rounded-2xl shadow-sm p-5 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.daily_averages}>
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#94a3b8" }} tickFormatter={(d) => d.slice(5)} />
                <YAxis domain={[40, 260]} tick={{ fontSize: 11, fill: "#94a3b8" }} />
                <Tooltip />
                <ReferenceLine y={70} stroke="#E08E2B" strokeDasharray="4 4" />
                <ReferenceLine y={180} stroke="#E08E2B" strokeDasharray="4 4" />
                <Line type="monotone" dataKey="average" stroke="#075A9C" strokeWidth={2.5} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
    </div>
  );
}

function StatCard({ label, value, color = "text-brand-darkest" }) {
  return (
    <div className="bg-white rounded-xl p-4 shadow-sm text-center">
      <p className="font-body text-xs text-slate-400 mb-1">{label}</p>
      <p className={`font-display font-bold text-xl ${color}`}>{value}</p>
    </div>
  );
}
