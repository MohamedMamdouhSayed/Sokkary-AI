import { useEffect, useState } from "react";
import { addReminder, listReminders, toggleReminderActive, confirmReminder } from "../api/client";
import { useLanguage } from "../context/LanguageContext";

const TYPE_KEY = { Medication: "medication", Glucose_Check: "glucoseCheck", Appointment: "appointment" };

export default function Reminders() {
  const { t } = useLanguage();
  const [reminders, setReminders] = useState([]);
  const [title, setTitle] = useState("");
  const [type, setType] = useState("Medication");
  const [time, setTime] = useState("08:00");
  const [busy, setBusy] = useState(false);

  function load() {
    listReminders().then((res) => setReminders(res.data));
  }
  useEffect(load, []);

  async function submit(e) {
    e.preventDefault();
    if (!title) return;
    setBusy(true);
    try {
      await addReminder({ title, reminder_type: type, time_of_day: time });
      setTitle("");
      load();
    } finally {
      setBusy(false);
    }
  }

  async function handleConfirm(id) {
    await confirmReminder(id);
    load();
  }
  async function handleToggle(id) {
    await toggleReminderActive(id);
    load();
  }

  return (
    <div className="max-w-2xl mx-auto px-5 py-8">
      <h1 className="font-display font-bold text-2xl text-brand-darkest mb-6">{t("platform.remindersTitle")}</h1>

      <form onSubmit={submit} className="bg-white rounded-2xl shadow-sm p-5 flex flex-col gap-3 mb-6">
        <input placeholder={t("platform.title")} value={title} onChange={(e) => setTitle(e.target.value)}
          className="font-body border border-brand-light rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-brand" />
        <div className="flex gap-3">
          <div className="flex-1">
            <label className="font-body text-xs text-slate-500 mb-1 block">{t("platform.readingType")}</label>
            <select value={type} onChange={(e) => setType(e.target.value)}
              className="w-full font-body border border-brand-light rounded-lg px-3 py-2 bg-white">
              {Object.entries(TYPE_KEY).map(([v, k]) => <option key={v} value={v}>{t(`platform.${k}`)}</option>)}
            </select>
          </div>
          <div className="flex-1">
            <label className="font-body text-xs text-slate-500 mb-1 block">{t("platform.time")}</label>
            <input type="time" value={time} onChange={(e) => setTime(e.target.value)}
              className="w-full font-body border border-brand-light rounded-lg px-3 py-2" />
          </div>
        </div>
        <button type="submit" disabled={busy}
          className="bg-brand-dark text-white font-body py-2.5 rounded-lg hover:bg-brand-darkest disabled:opacity-60 font-medium">
          {t("platform.addReminder")}
        </button>
      </form>

      <div className="flex flex-col gap-2">
        {reminders.map((r) => (
          <div key={r.id} className={`bg-white rounded-xl px-4 py-3 flex items-center justify-between shadow-sm ${!r.is_active ? "opacity-50" : ""}`}>
            <div>
              <p className="font-body text-sm text-slate-700">{r.title}</p>
              <p className="font-body text-xs text-slate-400">{t(`platform.${TYPE_KEY[r.reminder_type]}`)} · {r.time_of_day}</p>
            </div>
            <div className="flex items-center gap-2">
              {r.is_active && (
                r.completed_today ? (
                  <span className="font-body text-xs text-allowed-700 bg-allowed-50 px-2.5 py-1 rounded-full">{t("platform.doneToday")}</span>
                ) : (
                  <button onClick={() => handleConfirm(r.id)}
                    className="font-body text-xs text-white bg-allowed-400 hover:bg-allowed-700 px-2.5 py-1.5 rounded-lg transition-colors">
                    {t("platform.markDone")}
                  </button>
                )
              )}
              <button onClick={() => handleToggle(r.id)} className="font-body text-xs text-slate-400 underline">
                {r.is_active ? t("platform.pause") : t("platform.resume")}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
