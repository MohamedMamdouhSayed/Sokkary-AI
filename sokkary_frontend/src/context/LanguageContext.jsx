import { createContext, useContext, useEffect, useState } from "react";
import { t as translate } from "../i18n/strings";

const LanguageContext = createContext(null);

export function LanguageProvider({ children }) {
  // English by default per the design spec — Arabic is an explicit,
  // persisted opt-in from Profile → Language, never assumed.
  const [lang, setLangState] = useState(() => localStorage.getItem("sokkary_lang") || "en");

  useEffect(() => {
    document.documentElement.lang = lang === "ar" ? "ar" : "en";
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    localStorage.setItem("sokkary_lang", lang);
  }, [lang]);

  function setLang(next) {
    setLangState(next);
  }

  function t(path) {
    return translate(lang, path);
  }

  return (
    <LanguageContext.Provider value={{ lang, setLang, t, dir: lang === "ar" ? "rtl" : "ltr" }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const ctx = useContext(LanguageContext);
  if (!ctx) throw new Error("useLanguage must be used inside LanguageProvider");
  return ctx;
}
