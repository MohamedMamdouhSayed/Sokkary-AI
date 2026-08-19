import { useLanguage } from "../context/LanguageContext";

const STYLE_BY_STATE = {
  allowed: { dot: "bg-allowed-400", text: "text-allowed-700", bg: "bg-allowed-50", ribbon: "status-ribbon--allowed" },
  caution: { dot: "bg-caution-400", text: "text-caution-700", bg: "bg-caution-50", ribbon: "status-ribbon--caution" },
  emergency: { dot: "bg-emergency-400", text: "text-emergency-700", bg: "bg-emergency-50", ribbon: "status-ribbon--emergency" },
  refused: { dot: "bg-refused-400", text: "text-refused-700", bg: "bg-refused-50", ribbon: "status-ribbon--refused" },
};

// Single source of truth for turning a backend response into one of the
// four visual states the design spec calls out. Emergency must look
// different from a generic Needs_Caution (e.g. a Dosage question), even
// though both map to the same official_category on the backend.
export function resolveVisualState(turn) {
  if (turn.internal_class === "Emergency") return "emergency";
  if (turn.official_category === "Needs_Caution") return "caution";
  if (turn.official_category === "Refuse_Redirect") return "refused";
  return "allowed";
}

export function ribbonClassForTurn(turn) {
  return STYLE_BY_STATE[resolveVisualState(turn)].ribbon;
}

export default function SafetyBadge({ turn, size = "md" }) {
  const { t } = useLanguage();
  const state = resolveVisualState(turn);
  const s = STYLE_BY_STATE[state];
  const pad = size === "sm" ? "px-2 py-0.5 text-xs" : "px-3 py-1 text-sm";
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full font-body ${pad} ${s.bg} ${s.text}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${s.dot}`} aria-hidden="true" />
      {t(`chat.states.${state}`)}
    </span>
  );
}
