import { useEffect, useState } from "react";
import { addMeal, listMeals } from "../api/client";
import { useLanguage } from "../context/LanguageContext";

const TYPE_KEY = { Breakfast: "breakfast", Lunch: "lunch", Dinner: "dinner", Snack: "snack" };

export default function Meals() {
  const { t } = useLanguage();
  const [meals, setMeals] = useState([]);
  const [description, setDescription] = useState("");
  const [carbs, setCarbs] = useState("");
  const [type, setType] = useState("Breakfast");
  const [busy, setBusy] = useState(false);

  function load() {
    listMeals(30).then((res) => setMeals(res.data));
  }
  useEffect(load, []);

  async function submit(e) {
    e.preventDefault();
    if (!description) return;
    setBusy(true);
    try {
      await addMeal({ description, carbs_g: carbs ? Number(carbs) : null, meal_type: type });
      setDescription(""); setCarbs("");
      load();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-2xl mx-auto px-5 py-8">
      <h1 className="font-display font-bold text-2xl text-brand-darkest mb-6">{t("nav.meals")}</h1>

      <form onSubmit={submit} className="bg-white rounded-2xl shadow-sm p-5 flex flex-col gap-3 mb-6">
        <input placeholder={t("platform.description")} value={description} onChange={(e) => setDescription(e.target.value)}
          className="font-body border border-brand-light rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-brand" />
        <div className="flex gap-3">
          <div className="flex-1">
            <label className="font-body text-xs text-slate-500 mb-1 block">{t("platform.carbs")}</label>
            <input type="number" value={carbs} onChange={(e) => setCarbs(e.target.value)}
              className="w-full font-body border border-brand-light rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-brand" />
          </div>
          <div className="flex-1">
            <label className="font-body text-xs text-slate-500 mb-1 block">{t("platform.mealType")}</label>
            <select value={type} onChange={(e) => setType(e.target.value)}
              className="w-full font-body border border-brand-light rounded-lg px-3 py-2 bg-white">
              {Object.entries(TYPE_KEY).map(([v, k]) => <option key={v} value={v}>{t(`platform.${k}`)}</option>)}
            </select>
          </div>
        </div>
        <button type="submit" disabled={busy}
          className="bg-brand-dark text-white font-body py-2.5 rounded-lg hover:bg-brand-darkest disabled:opacity-60 font-medium">
          {t("platform.addMeal")}
        </button>
      </form>

      <h2 className="font-display font-bold text-lg text-brand-dark mb-3">{t("platform.recentMeals")}</h2>
      {meals.length === 0 && <p className="font-body text-sm text-slate-400">{t("platform.noMeals")}</p>}
      <div className="flex flex-col gap-2">
        {meals.map((m) => (
          <div key={m.id} className="bg-white rounded-xl px-4 py-3 flex items-center justify-between shadow-sm">
            <div>
              <p className="font-body text-sm text-slate-700">{m.description}</p>
              <p className="font-body text-xs text-slate-400">
                {t(`platform.${TYPE_KEY[m.meal_type]}`)} · {new Date(m.logged_at).toLocaleString()}
              </p>
            </div>
            {m.carbs_g != null && (
              <span className="font-body text-xs text-brand-dark bg-brand-lightest px-2.5 py-1 rounded-full">
                {m.carbs_g}g
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
