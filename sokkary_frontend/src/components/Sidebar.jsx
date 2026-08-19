import { useEffect } from "react";
import { NavLink, useNavigate, useParams, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { useConversations } from "../context/ConversationsContext";
import { isAdminRole } from "../utils/roles";
import { deleteConversation } from "../api/client";
import Logo from "./Logo";

const PATIENT_LINKS = [
  { to: "/home", key: "home", icon: "⌂" },
  { to: "/glucose", key: "glucose", icon: "🩸" },
  { to: "/meals", key: "meals", icon: "🍽" },
  { to: "/trends", key: "trends", icon: "📈" },
  { to: "/patterns", key: "patterns", icon: "🔍" },
  { to: "/reports", key: "reports", icon: "📄" },
  { to: "/reminders", key: "reminders", icon: "⏰" },
  { to: "/care-team", key: "doctor", icon: "🩺" },
  { to: "/evidence", key: "evidence", icon: "📚" },
  { to: "/profile", key: "profile", icon: "👤" },
];

const DOCTOR_LINKS = [
  { to: "/doctor", key: "home", icon: "⌂" },
  { to: "/simple-chat", key: "ask", icon: "💬" },
];

const CAREGIVER_LINKS = [
  { to: "/caregiver", key: "home", icon: "⌂" },
  { to: "/simple-chat", key: "ask", icon: "💬" },
];

const ADMIN_LINKS = [
  { to: "/admin", key: "home", icon: "⌂" },
];

function linksForRole(role) {
  if (role === "patient") return PATIENT_LINKS;
  if (role === "doctor") return DOCTOR_LINKS;
  if (role === "caregiver") return CAREGIVER_LINKS;
  if (isAdminRole(role)) return ADMIN_LINKS;
  return [];
}

export default function Sidebar() {
  const { user, logout } = useAuth();
  const { t, lang, setLang } = useLanguage();
  const { conversations, refresh } = useConversations();
  const { conversationId: activeId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();

  const isPatient = user?.role === "patient";
  const links = linksForRole(user?.role);

  useEffect(() => {
    if (isPatient) refresh();
  }, [isPatient, refresh]);

  useEffect(() => {
    if (location.state?.unauthorized) {
      navigate(location.pathname, { replace: true, state: {} });
    }
  }, [location.state, location.pathname, navigate]);

  return (
    <aside className="hidden md:flex md:flex-col w-64 shrink-0 bg-white border-e border-brand-light h-screen sticky top-0 px-4 py-5">
      <Logo size={32} />

      <div className="flex-1 overflow-y-auto -mx-1 px-1 mt-8">
        <nav className="flex flex-col gap-1">
          {isPatient && (
            <button
              type="button"
              onClick={() => navigate("/chat")}
              className="flex items-center gap-3 font-body text-sm px-3 py-2.5 rounded-lg bg-brand-dark text-white hover:bg-brand-darkest mb-1 text-start"
            >
              <span aria-hidden="true">💬</span>
              {t("nav.ask")}
            </button>
          )}
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              className={({ isActive }) =>
                `flex items-center gap-3 font-body text-sm px-3 py-2.5 rounded-lg transition-colors ${
                  isActive ? "bg-brand-light text-brand-dark font-medium" : "text-slate-600 hover:bg-brand-lightest"
                }`
              }
            >
              <span aria-hidden="true">{link.icon}</span>
              {t(`nav.${link.key}`)}
            </NavLink>
          ))}
        </nav>

        {isPatient && (
          <div className="mt-5">
            <p className="font-body text-[11px] text-slate-400 uppercase tracking-wide px-3 mb-1.5">
              {lang === "ar" ? "المحادثات" : "Chats"}
            </p>
            <div className="flex flex-col gap-0.5">
              {conversations.map((c) => (
                <div
                  key={c.id}
                  className={`flex items-center gap-1 rounded-lg ${
                    activeId === c.id ? "bg-brand-lightest" : ""
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => navigate(`/chat/${c.id}`)}
                    className="flex-1 min-w-0 text-start font-body text-xs px-3 py-2 truncate text-slate-500 hover:text-brand-dark"
                    title={c.title}
                  >
                    {c.title || "…"}
                  </button>
                  <button
                    type="button"
                    title={t("chat.deleteChat")}
                    onClick={async (e) => {
                      e.stopPropagation();
                      if (!window.confirm(t("chat.deleteConfirm"))) return;
                      await deleteConversation(c.id);
                      await refresh();
                      if (activeId === c.id) navigate("/chat");
                    }}
                    className="shrink-0 px-2 py-1 text-slate-400 hover:text-emergency-700 text-xs"
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="mt-auto flex flex-col gap-4 pt-4">
        {user && (
          <div className="px-3 py-2 rounded-lg bg-brand-lightest">
            <p className="font-body text-xs text-slate-500">{user.full_name}</p>
            <p className="font-body text-[11px] text-brand-dark capitalize">{user.role?.replace("_", " ")}</p>
          </div>
        )}

        <div className="flex items-center gap-2 font-body text-xs text-slate-500 px-3">
          <span className="w-1.5 h-1.5 rounded-full bg-allowed-400" />
          System Status
        </div>

        <div className="px-3">
          <p className="font-body text-xs text-slate-400 mb-1">{t("nav.settings")}</p>
          <select
            value={lang}
            onChange={(e) => setLang(e.target.value)}
            className="w-full font-body text-sm border border-brand-light rounded-lg px-2 py-1.5 bg-white"
          >
            <option value="en">English</option>
            <option value="ar">العربية</option>
          </select>
        </div>

        <button
          type="button"
          onClick={() => { logout(); navigate("/login"); }}
          className="font-body text-sm text-emergency-700 px-3 py-2 text-start hover:bg-emergency-50 rounded-lg"
        >
          {t("nav.logout")}
        </button>
      </div>
    </aside>
  );
}
