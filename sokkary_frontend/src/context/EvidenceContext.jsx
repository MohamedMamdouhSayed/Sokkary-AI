import { createContext, useContext, useState } from "react";

const EvidenceContext = createContext(null);

// The backend doesn't (yet) expose a "list all my past citations" endpoint —
// only per-conversation history. For the hackathon MVP, we accumulate
// citations client-side as chat responses arrive during the session. This
// is a deliberate scope decision, not an oversight: a real "evidence
// library" that survives page reloads needs a backend endpoint that
// aggregates citations across a patient's conversations.
export function EvidenceProvider({ children }) {
  const [items, setItems] = useState([]); // [{ ...citation, query, officialCategory, internalClass, clinicalContext }]

  function addFromResponse(turn) {
    if (!turn.citations?.length) return;
    setItems((prev) => {
      const seen = new Set(prev.map((i) => i.chunk_id));
      const fresh = turn.citations
        .filter((c) => !seen.has(c.chunk_id))
        .map((c) => ({
          ...c,
          query: turn.query,
          diabetesType: turn.diabetes_type,
          clinicalContext: turn.clinical_context,
          confidence: turn.confidence,
        }));
      return [...fresh, ...prev];
    });
  }

  return (
    <EvidenceContext.Provider value={{ items, addFromResponse }}>
      {children}
    </EvidenceContext.Provider>
  );
}

export function useEvidence() {
  const ctx = useContext(EvidenceContext);
  if (!ctx) throw new Error("useEvidence must be used inside EvidenceProvider");
  return ctx;
}
