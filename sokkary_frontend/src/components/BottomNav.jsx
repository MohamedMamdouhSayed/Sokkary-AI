import { NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { isAdminRole } from "../utils/roles";

const PATIENT_LINKS = [
  { to: "/home", key: "home", icon: "⌂" },
  { to: "/chat", key: "ask", icon: "💬" },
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

export default function BottomNav() {
  const { user } = useAuth();
  const { t } = useLanguage();
  const links = linksForRole(user?.role);
  if (!links.length) return null;

  return (
    <nav className="md:hidden fixed bottom-0 inset-x-0 bg-white border-t border-brand-light flex justify-around py-2 z-10">
      {links.map((link) => (
        <NavLink
          key={link.to}
          to={link.to}
          className={({ isActive }) =>
            `flex flex-col items-center gap-0.5 font-body text-[11px] px-3 py-1 ${
              isActive ? "text-brand-dark" : "text-slate-400"
            }`
          }
        >
          <span aria-hidden="true" className="text-lg leading-none">{link.icon}</span>
          {t(`nav.${link.key}`)}
        </NavLink>
      ))}
    </nav>
  );
}
