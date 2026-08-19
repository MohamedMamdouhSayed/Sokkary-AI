import { useEffect, useState } from "react";
import { addGlucoseReading, listGlucoseReadings } from "../api/client";
import { useLanguage } from "../context/LanguageContext";

const TYPE_KEY = { Fasting: "fasting", Post_Meal: "postMeal", Random: "random", Bedtime: "bedtime" };

function pillColor(value) {
  if (value < 70) return "bg-emergency-50 text-emergency-700";
  if (value > 180) return "bg-caution-50 text-caution-700";
  return "bg-allowed-50 text-allowed-700";
}

export default function GlucoseLog() {
  const { t } = useLanguage();
  const [readings, setReadings] = useState([]);
  const [value, setValue] = useState("");
  const [type, setType] = useState("Random");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  function load() {
    listGlucoseReadings(30).then((res) => setReadings(res.data));
  }
  useEffect(load, []);

  async function submit(e) {
    e.preventDefault();
    if (!value) return;
    setBusy(true);
    try {
      await addGlucoseReading({ value_mgdl: Number(value), reading_type: type, note: note || null });
      setValue(""); setNote("");
      load();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-2xl mx-auto px-5 py-8">
      <h1 className="font-display font-bold text-2xl text-brand-darkest mb-6">{t("nav.glucose")}</h1>

      <form onSubmit={submit} className="bg-white rounded-2xl shadow-sm p-5 flex flex-col gap-3 mb-6">
        <div className="flex gap-3">
          <div className="flex-1">
            <label className="font-body text-xs text-slate-500 mb-1 block">{t("platform.value")}</label>
            <input type="number" value={value} onChange={(e) => setValue(e.target.value)}
              className="w-full font-body border border-brand-light rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-brand" />
          </div>
          <div className="flex-1">
            <label className="font-body text-xs text-slate-500 mb-1 block">{t("platform.readingType")}</label>
            <select value={type} onChange={(e) => setType(e.target.value)}
              className="w-full font-body border border-brand-light rounded-lg px-3 py-2 bg-white">
              {Object.entries(TYPE_KEY).map(([v, k]) => <option key={v} value={v}>{t(`platform.${k}`)}</option>)}
            </select>
          </div>
        </div>
        <input placeholder={t("platform.note")} value={note} onChange={(e) => setNote(e.target.value)}
          className="font-body border border-brand-light rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-brand" />
        <button type="submit" disabled={busy}
          className="bg-brand-dark text-white font-body py-2.5 rounded-lg hover:bg-brand-darkest disabled:opacity-60 font-medium">
          {t("platform.addReading")}
        </button>
      </form>

      <h2 className="font-display font-bold text-lg text-brand-dark mb-3">{t("platform.recentReadings")}</h2>
      {readings.length === 0 && <p className="font-body text-sm text-slate-400">{t("platform.noReadings")}</p>}
      <div className="flex flex-col gap-2">
        {readings.map((r) => (
          <div key={r.id} className="bg-white rounded-xl px-4 py-3 flex items-center justify-between shadow-sm">
            <div>
              <p className="font-body text-sm text-slate-700">{t(`platform.${TYPE_KEY[r.reading_type]}`)}</p>
              <p className="font-body text-xs text-slate-400">{new Date(r.recorded_at).toLocaleString()}</p>
              {r.note && <p className="font-body text-xs text-slate-500 mt-0.5">{r.note}</p>}
            </div>
            <span className={`font-body text-sm font-semibold px-2.5 py-1 rounded-full ${pillColor(r.value_mgdl)}`}>
              {r.value_mgdl}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
