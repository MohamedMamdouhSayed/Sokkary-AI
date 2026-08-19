import { useEffect, useState } from "react";
import { connectDoctor, getMyDoctor, addCaregiver } from "../api/client";
import { useLanguage } from "../context/LanguageContext";

export default function CareTeam() {
  const { t } = useLanguage();
  const [doctor, setDoctor] = useState(undefined); // undefined = loading, null = none
  const [doctorEmail, setDoctorEmail] = useState("");
  const [doctorMsg, setDoctorMsg] = useState("");
  const [busyDoctor, setBusyDoctor] = useState(false);

  const [caregiverEmail, setCaregiverEmail] = useState("");
  const [permission, setPermission] = useState("Monitor_only");
  const [caregiverMsg, setCaregiverMsg] = useState("");
  const [busyCaregiver, setBusyCaregiver] = useState(false);

  useEffect(() => {
    getMyDoctor().then((res) => setDoctor(res.data));
  }, []);

  async function submitDoctor(e) {
    e.preventDefault();
    setBusyDoctor(true);
    setDoctorMsg("");
    try {
      const res = await connectDoctor(doctorEmail);
      setDoctor({ full_name: res.data.doctor_name, email: doctorEmail });
      setDoctorMsg("");
    } catch (err) {
      setDoctorMsg(err.response?.data?.detail || "Something went wrong");
    } finally {
      setBusyDoctor(false);
    }
  }

  async function submitCaregiver(e) {
    e.preventDefault();
    setBusyCaregiver(true);
    setCaregiverMsg("");
    try {
      await addCaregiver({ caregiver_email: caregiverEmail, permission_level: permission });
      setCaregiverMsg(t("platform.saved"));
    } catch {
      setCaregiverMsg("Something went wrong");
    } finally {
      setBusyCaregiver(false);
    }
  }

  return (
    <div className="max-w-2xl mx-auto px-5 py-8 flex flex-col gap-8">
      <section>
        <h1 className="font-display font-bold text-2xl text-brand-darkest mb-4">{t("platform.doctorTitle")}</h1>
        <div className="bg-white rounded-2xl shadow-sm p-5">
          {doctor === undefined && <p className="font-body text-sm text-slate-400">…</p>}
          {doctor === null && <p className="font-body text-sm text-slate-400 mb-4">{t("platform.notConnected")}</p>}
          {doctor && (
            <p className="font-body text-sm text-slate-700 mb-4">
              {t("platform.connected")} <span className="font-medium">{doctor.full_name}</span>
            </p>
          )}
          {!doctor && (
            <form onSubmit={submitDoctor} className="flex gap-2">
              <input
                type="email" placeholder={t("platform.doctorEmail")} value={doctorEmail}
                onChange={(e) => setDoctorEmail(e.target.value)}
                className="flex-1 font-body border border-brand-light rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-brand"
              />
              <button type="submit" disabled={busyDoctor}
                className="bg-brand-dark text-white font-body px-4 py-2 rounded-lg hover:bg-brand-darkest disabled:opacity-60 shrink-0">
                {t("platform.connect")}
              </button>
            </form>
          )}
          {doctorMsg && <p className="font-body text-xs text-emergency-700 mt-2">{doctorMsg}</p>}
        </div>
      </section>

      <section>
        <h2 className="font-display font-bold text-2xl text-brand-darkest mb-4">{t("platform.careCircleTitle")}</h2>
        <div className="bg-white rounded-2xl shadow-sm p-5">
          <form onSubmit={submitCaregiver} className="flex flex-col gap-3">
            <input
              type="email" placeholder={t("platform.caregiverEmail")} value={caregiverEmail}
              onChange={(e) => setCaregiverEmail(e.target.value)}
              className="font-body border border-brand-light rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-brand"
            />
            <div>
              <p className="font-body text-xs text-slate-500 mb-2">{t("platform.permission")}</p>
              <div className="flex gap-2">
                {[{ v: "Monitor_only", k: "monitorOnly" }, { v: "Emergency_contact", k: "emergencyContact" }].map((opt) => (
                  <button type="button" key={opt.v} onClick={() => setPermission(opt.v)}
                    className={`flex-1 font-body text-sm py-2 rounded-lg border transition-colors ${
                      permission === opt.v ? "bg-brand-dark text-white border-brand-dark" : "border-brand-light text-brand-dark hover:bg-brand-lightest"
                    }`}>
                    {t(`platform.${opt.k}`)}
                  </button>
                ))}
              </div>
            </div>
            <button type="submit" disabled={busyCaregiver}
              className="bg-brand-dark text-white font-body py-2.5 rounded-lg hover:bg-brand-darkest disabled:opacity-60 font-medium">
              {t("platform.save")}
            </button>
            {caregiverMsg && <p className="font-body text-xs text-allowed-700">{caregiverMsg}</p>}
          </form>
        </div>
      </section>
    </div>
  );
}
