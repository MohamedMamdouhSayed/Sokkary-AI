import { useState, useMemo } from "react";
import { useLanguage } from "../context/LanguageContext";
import { useEvidence } from "../context/EvidenceContext";

export default function Evidence() {
  const { t } = useLanguage();
  const { items } = useEvidence();
  const [active, setActive] = useState(null);

  const bySource = useMemo(() => {
    const groups = {};
    for (const item of items) {
      const key = item.document_name;
      groups[key] = groups[key] || [];
      groups[key].push(item);
    }
    return groups;
  }, [items]);

  return (
    <div className="max-w-3xl mx-auto px-5 py-8">
      <h1 className="font-display font-bold text-2xl text-brand-darkest">{t("evidence.title")}</h1>
      <p className="font-body text-sm text-slate-500 mt-1 mb-6">{t("evidence.subtitleBody")}</p>

      {items.length === 0 && (
        <p className="font-body text-sm text-slate-400 bg-white rounded-xl p-6 text-center">{t("evidence.empty")}</p>
      )}

      {Object.entries(bySource).map(([source, docs]) => (
        <div key={source} className="mb-6">
          <div className="flex items-center justify-between mb-2">
            <p className="font-display font-bold text-brand-dark">{source}</p>
            <span className="font-body text-xs text-slate-400">{t("evidence.sources")(docs.length)}</span>
          </div>
          <div className="flex flex-col gap-2">
            {docs.map((d, i) => (
              <div key={i} className="bg-white rounded-xl p-4 shadow-sm flex items-center justify-between gap-4">
                <div>
                  <p className="font-body text-sm text-slate-800">{d.section_title}</p>
                  <p className="font-body text-xs text-slate-400 mt-0.5">p.{d.page_number}</p>
                </div>
                <button
                  onClick={() => setActive(d)}
                  className="font-body text-xs text-brand-dark shrink-0 whitespace-nowrap"
                >
                  {t("evidence.openEvidence")}
                </button>
              </div>
            ))}
          </div>
        </div>
      ))}

      {active && <EvidenceViewer item={active} onClose={() => setActive(null)} />}
    </div>
  );
}

function EvidenceViewer({ item, onClose }) {
  const { t } = useLanguage();
  return (
    <div className="fixed inset-0 bg-black/30 flex items-center justify-center px-4 z-20" onClick={onClose}>
      <div className="bg-white rounded-2xl max-w-md w-full p-6" onClick={(e) => e.stopPropagation()}>
        <p className="font-display font-bold text-lg text-brand-darkest">{item.document_name}</p>
        <p className="font-body text-sm text-slate-500">{item.section_title}</p>
        <p className="font-body text-xs text-slate-400 mt-0.5">p.{item.page_number}</p>

        <div className="h-px bg-brand-lightest my-4" />

        <p className="font-body text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
          {t("evidence.retrievedEvidence")}
        </p>
        <p className="font-body text-sm text-slate-700 bg-brand-lightest rounded-lg p-3">{item.text}</p>

        <div className="h-px bg-brand-lightest my-4" />

        <p className="font-body text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
          {t("evidence.viewerMetadata")}
        </p>
        <dl className="font-body text-sm text-slate-600 space-y-1">
          {item.clinicalContext && (
            <div className="flex justify-between">
              <dt className="text-slate-400">{t("evidence.clinicalContext")}</dt>
              <dd>{item.clinicalContext}</dd>
            </div>
          )}
          {item.confidence && (
            <div className="flex justify-between">
              <dt className="text-slate-400">{t("chat.confidenceLabel")}</dt>
              <dd>{item.confidence}</dd>
            </div>
          )}
          <div className="flex justify-between">
            <dt className="text-slate-400">{t("evidence.chunkId")}</dt>
            <dd className="font-mono text-xs">{item.chunk_id}</dd>
          </div>
        </dl>

        <button
          onClick={onClose}
          className="w-full mt-6 font-body text-sm text-brand-dark border border-brand-light rounded-lg py-2 hover:bg-brand-lightest"
        >
          ×
        </button>
      </div>
    </div>
  );
}
