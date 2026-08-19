import { createContext, useContext, useState, useCallback } from "react";
import { listConversations } from "../api/client";

const ConversationsContext = createContext(null);

// Backend-persisted chat history (tied to the patient's account, never
// just frontend state) — see GET /chat/conversations. This context just
// caches the list so both the Sidebar and the Chat page can refresh it
// from one place after every turn.
export function ConversationsProvider({ children }) {
  const [conversations, setConversations] = useState([]);
  const [loaded, setLoaded] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const res = await listConversations();
      setConversations(res.data);
      setLoaded(true);
    } catch {
      // Not logged in yet / not a patient — leave the list empty.
    }
  }, []);

  return (
    <ConversationsContext.Provider value={{ conversations, loaded, refresh }}>
      {children}
    </ConversationsContext.Provider>
  );
}

export function useConversations() {
  const ctx = useContext(ConversationsContext);
  if (!ctx) throw new Error("useConversations must be used inside ConversationsProvider");
  return ctx;
}
