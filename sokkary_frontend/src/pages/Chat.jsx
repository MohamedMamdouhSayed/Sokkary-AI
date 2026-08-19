import { useState, useRef, useEffect } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { sendChatQuery, getChatHistory, deleteConversation } from "../api/client";
import { useLanguage } from "../context/LanguageContext";
import { useEvidence } from "../context/EvidenceContext";
import { useConversations } from "../context/ConversationsContext";
import SafetyBadge, { resolveVisualState } from "../components/SafetyBadge";

const RING_BY_STATE = {
  allowed: "border-allowed-400",
  caution: "border-caution-400",
  emergency: "border-emergency-400",
  refused: "border-refused-400",
};

function ResponseBlock({ turn }) {
  const { t } = useLanguage();
  const [showEvidence, setShowEvidence] = useState(false);
  const state = resolveVisualState(turn);

  return (
    <div className="flex flex-col gap-3">
      <div className="self-end bg-brand-dark text-white font-body px-4 py-2.5 rounded-2xl rtl:rounded-tl-sm ltr:rounded-tr-sm max-w-[80%]">
        {turn.query}
      </div>

      {/* Recommendation card */}
      <div className={`bg-white rounded-2xl shadow-sm p-5 max-w-[90%] border-s-4 ${RING_BY_STATE[state]}`}>
        <p className="font-body text-xs font-semibold text-brand-dark uppercase tracking-wide mb-2">
          {t("chat.recommendation")}
        </p>
        <p className="font-body text-slate-800 leading-relaxed">{turn.recommendation}</p>
        {turn.recommendation && (
          <button
            type="button"
            onClick={() => {
              if (!window.speechSynthesis) return;
              window.speechSynthesis.cancel();
              const u = new SpeechSynthesisUtterance(turn.recommendation);
              u.lang = /[\u0600-\u06FF]/.test(turn.recommendation) ? "ar-EG" : "en-US";
              window.speechSynthesis.speak(u);
            }}
            className="font-body text-xs text-brand-dark underline mt-3"
          >
            {t("chat.listen")}
          </button>
        )}
      </div>

      {/* Supporting evidence card */}
      {turn.supporting_evidence?.length > 0 && (
        <div className="bg-white rounded-2xl shadow-sm p-5 max-w-[90%]">
          <p className="font-body text-xs font-semibold text-brand-dark uppercase tracking-wide mb-2">
            {t("chat.supportingEvidence")}
          </p>
          <ul className="font-body text-sm text-slate-600 space-y-1.5 list-disc ps-4">
            {turn.supporting_evidence.map((e, i) => <li key={i}>{e}</li>)}
          </ul>
        </div>
      )}

      {/* Citation card(s) */}
      {turn.citations?.length > 0 && (
        <div className="bg-white rounded-2xl shadow-sm p-5 max-w-[90%]">
          <p className="font-body text-xs font-semibold text-slate-400 uppercase tracking-wide mb-3">
            {t("chat.source")}
          </p>
          {turn.citations.map((c, i) => (
            <div key={i} className={i > 0 ? "mt-4 pt-4 border-t border-brand-lightest" : ""}>
              <div className="flex items-center justify-between">
                <p className="font-body font-medium text-slate-800">{c.document_name}</p>
                {c.similarity_score != null && (
                  <span className="font-body text-xs font-semibold px-2 py-0.5 rounded-full bg-brand-lightest text-brand-dark">
                    {(c.similarity_score * 100).toFixed(0)}% match
                  </span>
                )}
              </div>
              <p className="font-body text-sm text-slate-500">{c.section_title}</p>
              <p className="font-body text-xs text-slate-400 mt-1">
                {t("evidence.chunkId")}: <span className="font-mono">{c.chunk_id}</span> · p.{c.page_number}
              </p>
              <button
                onClick={() => setShowEvidence((v) => !v)}
                className="font-body text-xs text-brand-dark underline mt-2"
              >
                {showEvidence ? "—" : t("chat.viewEvidence")}
              </button>
              {showEvidence && (
                <p className="font-body text-sm text-slate-600 bg-brand-lightest rounded-lg p-3 mt-2">{c.text}</p>
              )}
              <button
                type="button"
                onClick={() => {
                  const blob = new Blob(
                    [`${c.document_name}\n${c.section_title || ""}\n\n${c.text || ""}`],
                    { type: "text/plain;charset=utf-8" },
                  );
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement("a");
                  a.href = url;
                  a.download = `${(c.document_name || "source").replace(/\s+/g, "_")}.txt`;
                  a.click();
                  URL.revokeObjectURL(url);
                }}
                className="font-body text-xs text-brand-dark underline mt-2 ms-3"
              >
                {t("chat.downloadSource")}
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Confidence & Safety card */}
      <div className="bg-white rounded-2xl shadow-sm p-5 max-w-[90%]">
        <p className="font-body text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
          {t("chat.confidenceSafety")}
        </p>
        <div className="flex items-center justify-between">
          <SafetyBadge turn={turn} />
          {turn.confidence && (
            <span className="font-body text-xs text-slate-400">{t("chat.confidenceLabel")}: {turn.confidence}</span>
          )}
        </div>
        {turn.is_escalated && (
          <>
            <p className="font-body text-xs text-caution-700 bg-caution-50 rounded-lg px-3 py-2 mt-3">
              {t("chat.escalatedNote")}
            </p>
            <button className="font-body text-xs text-white bg-emergency-400 hover:bg-emergency-700 rounded-lg px-3 py-2 mt-2 transition-colors">
              {t("chat.escalate")}
            </button>
          </>
        )}
        {turn.message_id && (
          <Link to={`/judge/${turn.message_id}`} className="block font-body text-xs text-brand-dark underline mt-3">
            Judge Mode
          </Link>
        )}
      </div>
    </div>
  );
}

export default function Chat() {
  const { conversationId: urlConversationId } = useParams();
  const [message, setMessage] = useState("");
  const [conversationId, setConversationId] = useState(urlConversationId || null);
  const [turns, setTurns] = useState([]);
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [attachments, setAttachments] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(!!urlConversationId);
  const bottomRef = useRef(null);
  const fileRef = useRef(null);
  const { t, lang } = useLanguage();
  const { addFromResponse } = useEvidence();
  const { refresh: refreshConversations } = useConversations();
  const navigate = useNavigate();

  // Load an existing conversation's full message history when the URL
  // points to one — chat history is backend-persisted, not frontend state,
  // so a page refresh or a link from the sidebar must reload it here.
  useEffect(() => {
    if (!urlConversationId) {
      setConversationId(null);
      setTurns([]);
      return;
    }
    setLoadingHistory(true);
    getChatHistory(urlConversationId)
      .then((res) => {
        setConversationId(urlConversationId);
        setTurns(res.data);
      })
      .catch(() => setTurns([]))
      .finally(() => setLoadingHistory(false));
  }, [urlConversationId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns]);

  async function filesToAttachments(fileList) {
    const files = Array.from(fileList || []).slice(0, 5);
    const mapped = [];
    for (const file of files) {
      const isText =
        file.type.startsWith("text/") ||
        /\.(txt|md|csv|json|log)$/i.test(file.name);
      let text_content = null;
      if (isText) {
        text_content = (await file.text()).slice(0, 4000);
      } else if (file.type.startsWith("image/")) {
        text_content = `[Image attached: ${file.name}. Please consider this medical attachment in the diabetes-care answer.]`;
      } else {
        text_content = `[File attached: ${file.name} (${file.type || "unknown type"})]`;
      }
      mapped.push({
        filename: file.name,
        content_type: file.type || "application/octet-stream",
        text_content,
      });
    }
    return mapped;
  }

  function startVoice() {
    const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Rec) {
      window.alert(t("chat.voiceUnsupported"));
      return;
    }
    const rec = new Rec();
    rec.lang = lang === "ar" ? "ar-EG" : "en-US";
    rec.interimResults = false;
    rec.onstart = () => setListening(true);
    rec.onend = () => setListening(false);
    rec.onerror = () => setListening(false);
    rec.onresult = (e) => {
      const spoken = e.results[0][0].transcript;
      setMessage((prev) => (prev ? `${prev} ${spoken}` : spoken));
    };
    rec.start();
  }

  async function send(query) {
    const text = (query || "").trim();
    if ((!text && attachments.length === 0) || busy) return;
    setMessage("");
    const pendingFiles = attachments;
    setAttachments([]);
    setBusy(true);
    try {
      const res = await sendChatQuery({
        conversation_id: conversationId,
        message: text,
        attachments: pendingFiles,
      });
      const turn = res.data;
      const isNewConversation = !conversationId;
      setConversationId(res.data.conversation_id);
      setTurns((prev) => [...prev, turn]);
      addFromResponse(turn);
      refreshConversations();
      if (isNewConversation) {
        navigate(`/chat/${res.data.conversation_id}`, { replace: true });
      }
    } catch (err) {
      const detail = err.response?.data?.detail;
      setTurns((prev) => [
        ...prev,
        {
          query: text || pendingFiles.map((f) => f.filename).join(", "),
          official_category: "Refuse_Redirect",
          recommendation: typeof detail === "string" ? detail : "Connection error, please try again.",
          citations: [],
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteChat() {
    if (!conversationId) return;
    if (!window.confirm(t("chat.deleteConfirm"))) return;
    await deleteConversation(conversationId);
    await refreshConversations();
    setTurns([]);
    setConversationId(null);
    navigate("/chat", { replace: true });
  }

  return (
    <div className="max-w-2xl mx-auto flex flex-col h-screen">
      <div className="px-5 pt-5 pb-3 bg-white border-b border-brand-lightest flex items-start justify-between">
        <div>
          <p className="font-display font-bold text-lg text-brand-darkest">{t("chat.title")}</p>
          <p className="font-body text-xs text-slate-400">{t("chat.subtitle")}</p>
          <p className="font-body text-xs text-allowed-700 flex items-center gap-1.5 mt-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-allowed-400" /> {t("chat.evidenceActive")}
          </p>
        </div>
        {conversationId && (
          <div className="flex gap-2 shrink-0">
            <button
              type="button"
              onClick={handleDeleteChat}
              className="font-body text-xs text-emergency-700 border border-emergency-400/40 rounded-lg px-3 py-1.5 hover:bg-emergency-50"
            >
              {t("chat.deleteChat")}
            </button>
            <button
              type="button"
              onClick={() => navigate("/chat")}
              className="font-body text-xs text-brand-dark border border-brand-light rounded-lg px-3 py-1.5 hover:bg-brand-lightest"
            >
              + {t("nav.ask")}
            </button>
          </div>
        )}
      </div>

      <div className="flex-1 overflow-y-auto px-5 py-5 flex flex-col gap-6">
        {loadingHistory && <p className="font-body text-sm text-slate-400 text-center mt-10">…</p>}

        {!loadingHistory && turns.length === 0 && (
          <div className="mt-6">
            <p className="font-body text-sm text-slate-400 mb-3">{t("chat.tryAsking")}</p>
            <div className="flex flex-col gap-2">
              {t("chat.suggestions").map((s, i) => (
                <button
                  key={i}
                  onClick={() => send(s)}
                  className="font-body text-sm text-start text-brand-dark bg-white border border-brand-light rounded-xl px-4 py-3 hover:bg-brand-lightest transition-colors"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}
        {!loadingHistory && turns.map((turn, i) => <ResponseBlock key={turn.message_id || i} turn={turn} />)}
        <div ref={bottomRef} />
      </div>

      <div className="p-4 border-t border-brand-lightest bg-white">
        {attachments.length > 0 && (
          <p className="font-body text-xs text-brand-dark mb-2">
            {typeof t("chat.filesAttached") === "function" ? t("chat.filesAttached")(attachments.length) : attachments.map((f) => f.filename).join(", ")}
          </p>
        )}
        <form onSubmit={(e) => { e.preventDefault(); send(message); }} className="flex gap-2 items-center">
          <input
            ref={fileRef}
            type="file"
            multiple
            className="hidden"
            onChange={async (e) => {
              const next = await filesToAttachments(e.target.files);
              setAttachments((prev) => [...prev, ...next].slice(0, 5));
              e.target.value = "";
            }}
          />
          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            title={t("chat.attach")}
            className="font-body text-lg px-3 py-2.5 rounded-xl border border-brand-light hover:bg-brand-lightest"
          >
            📎
          </button>
          <button
            type="button"
            onClick={startVoice}
            title={t("chat.voice")}
            className={`font-body text-lg px-3 py-2.5 rounded-xl border ${listening ? "border-emergency-400 bg-emergency-50" : "border-brand-light hover:bg-brand-lightest"}`}
          >
            {listening ? "●" : "🎤"}
          </button>
          <input
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder={listening ? t("chat.listening") : t("chat.placeholder")}
            className="flex-1 font-body border border-brand-light rounded-xl px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand"
          />
          <button
            type="submit"
            disabled={busy}
            className="bg-brand-dark text-white font-body px-5 py-2.5 rounded-xl hover:bg-brand-darkest disabled:opacity-60"
          >
            {busy ? "…" : "➤"}
          </button>
        </form>
        <p className="font-body text-[11px] text-slate-400 mt-2 text-center">{t("chat.disclaimer")}</p>
      </div>
    </div>
  );
}
