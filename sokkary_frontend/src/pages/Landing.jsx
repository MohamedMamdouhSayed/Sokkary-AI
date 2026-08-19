import { Link } from "react-router-dom";
import Logo from "../components/Logo";
import { useLanguage } from "../context/LanguageContext";

export default function Landing() {
  const { t } = useLanguage();

  return (
    <div className="min-h-screen bg-gradient-to-b from-brand-lightest to-white">
      <header className="max-w-5xl mx-auto px-6 py-5 flex items-center justify-between">
        <Logo size={40} />
      </header>

      <div className="min-h-[75vh] flex flex-col items-center justify-center px-6 text-center gap-6">
        <Logo size={100} withText={false} />
        <div>
          <h1 className="font-display font-bold text-4xl text-brand-darkest">Sokkary</h1>
          <p className="font-body text-slate-600 mt-3 max-w-lg mx-auto text-lg">
            {t("landing.tagline")}
          </p>
        </div>

        <div className="flex gap-3 mt-2">
          <Link
            to="/register"
            className="bg-brand-dark text-white font-body px-7 py-3 rounded-xl hover:bg-brand-darkest transition-colors font-medium"
          >
            {t("landing.getStarted")}
          </Link>
          <a
            href="#learn-more"
            className="border border-brand-light text-brand-dark font-body px-7 py-3 rounded-xl hover:bg-brand-lightest transition-colors font-medium"
          >
            {t("landing.learnMore")}
          </a>
        </div>

        <p className="font-body text-xs text-slate-400 max-w-sm mt-4">{t("landing.disclaimer")}</p>
      </div>
    </div>
  );
}
