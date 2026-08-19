import { useState, useRef, useEffect } from "react";
import axios from "axios";
import { streamChat } from "../api/client";

// Use the Vite proxy for API requests in development
const API_BASE = "";

export default function SimpleChat() {
  const [message, setMessage] = useState("");
  const [turns, setTurns] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [streaming, setStreaming] = useState(false);
  const [currentResponse, setCurrentResponse] = useState("");
  const [language, setLanguage] = useState("English");
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns, currentResponse]);

  function detectLanguage(text) {
    const arabicChars = text.match(/[\u0600-\u06FF]/g);
    const latinChars = text.match(/[A-Za-z]/g);
    if (arabicChars && (!latinChars || arabicChars.length > latinChars.length)) {
      return "Arabic";
    }
    return "English";
  }

  async function send(query) {
    if (!query.trim() || busy) return;
    setMessage("");
    setBusy(true);
    setError(null);
    
    // Detect language from query
    const detectedLang = detectLanguage(query);
    setLanguage(detectedLang);
    
    // Add user message immediately
    setTurns((t) => [...t, { query, response: null, streaming: true }]);
    setCurrentResponse("");
    setStreaming(true);

    try {
      // Use streaming for better UX
      await streamChat(
        {
          question: query,
          diabetes_type: "Type_2",
          age_group: "Adult",
          language: detectedLang === "Arabic" ? "Arabic" : "English",
        },
        (event) => {
          // Handle streaming events
          if (event.type === 'start') {
            setCurrentResponse("Processing...");
          } else if (event.type === 'retrieval_complete') {
            setCurrentResponse("");
          } else if (event.type === 'token') {
            setCurrentResponse((prev) => prev + event.token);
          }
        },
        (err) => {
          console.error("Streaming error:", err);
          setError(err.message || "Failed to connect to the server");
          setTurns((t) => [
            ...t.slice(0, -1),
            { 
              query, 
              response: { 
                answer: "No reliable medical evidence was found.",
                confidence: "N/A",
                safety_status: "ERROR",
                retrieval_metrics: null,
                citations: [],
              },
              streaming: false,
            },
          ]);
          setStreaming(false);
        },
        (response) => {
          // Handle complete response
          setTurns((t) => {
            const newTurns = [...t];
            newTurns[newTurns.length - 1] = {
              query,
              response,
              streaming: false,
            };
            return newTurns;
          });
          setCurrentResponse("");
          setStreaming(false);
        }
      );
    } catch (err) {
      console.error("Error sending message:", err);
      setError(err.response?.data?.detail || err.message || "Failed to connect to the server");
      setTurns((t) => [
        ...t.slice(0, -1),
        { 
          query, 
          response: { 
            answer: "No reliable medical evidence was found.",
            confidence: "N/A",
            safety_status: "ERROR",
            retrieval_metrics: null,
            citations: [],
          },
          streaming: false,
        },
      ]);
      setStreaming(false);
    } finally {
      setBusy(false);
    }
  }

  function handleRetry() {
    if (turns.length > 0) {
      const lastTurn = turns[turns.length - 1];
      setTurns(turns.slice(0, -1));
      send(lastTurn.query);
    }
  }

  return (
    <div className="max-w-3xl mx-auto flex flex-col h-screen bg-gray-50">
      {/* Header */}
      <div className="px-6 py-4 bg-white border-b border-gray-200 shadow-sm">
        <h1 className="text-2xl font-bold text-gray-800">Sokkary Medical Chat</h1>
        <p className="text-sm text-gray-500 mt-1">Ask medical questions about diabetes</p>
        <div className="flex items-center gap-2 mt-2">
          <span className="text-xs text-gray-400">Language:</span>
          <button
            onClick={() => setLanguage("English")}
            className={`text-xs px-2 py-1 rounded ${language === "English" ? "bg-blue-100 text-blue-700" : "bg-gray-100 text-gray-600"}`}
          >
            English
          </button>
          <button
            onClick={() => setLanguage("Arabic")}
            className={`text-xs px-2 py-1 rounded ${language === "Arabic" ? "bg-blue-100 text-blue-700" : "bg-gray-100 text-gray-600"}`}
          >
            العربية
          </button>
        </div>
      </div>

      {/* Chat messages */}
      <div className="flex-1 overflow-y-auto px-6 py-6 flex flex-col gap-4">
        {turns.length === 0 && (
          <div className="mt-10 text-center">
            <p className="text-gray-500 mb-4">Try asking a medical question about diabetes:</p>
            <div className="flex flex-col gap-2 max-w-md mx-auto">
              {[
                "What is diabetes?",
                "What are the symptoms of high blood sugar?",
                "How can I manage my diabetes?",
                "What foods should I avoid with diabetes?",
              ].map((s, i) => (
                <button
                  key={i}
                  onClick={() => send(s)}
                  className="text-left text-gray-700 bg-white border border-gray-200 rounded-lg px-4 py-3 hover:bg-gray-50 transition-colors shadow-sm"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {turns.map((turn, i) => (
          <div key={i} className="flex flex-col gap-3">
            {/* User message */}
            <div className={`self-end bg-blue-600 text-white px-4 py-2.5 rounded-2xl rounded-tr-sm max-w-[80%] ${language === "Arabic" ? "rtl" : ""}`}>
              {turn.query}
            </div>

            {/* AI response */}
            <div className={`self-start bg-white rounded-2xl shadow-sm p-5 max-w-[90%] border border-gray-200 ${language === "Arabic" ? "rtl" : ""}`}>
              <div className="mb-3">
                <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
                  AI Answer
                </p>
                {turn.streaming ? (
                  <div className="text-gray-800 leading-relaxed whitespace-pre-wrap">
                    {currentResponse || <span className="animate-pulse">Thinking...</span>}
                  </div>
                ) : (
                  <p className="text-gray-800 leading-relaxed whitespace-pre-wrap">
                    {turn.response?.answer || "No response available"}
                  </p>
                )}
              </div>

              {/* Metrics */}
              {turn.response?.retrieval_metrics && (
                <div className="mt-4 pt-4 border-t border-gray-100">
                  <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
                    Retrieval Metrics
                  </p>
                  <div className="grid grid-cols-2 gap-2 text-sm">
                    <div>
                      <span className="text-gray-500">Top-K:</span>{" "}
                      <span className="font-medium">{turn.response.retrieval_metrics.top_k}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Retrieved:</span>{" "}
                      <span className="font-medium">{turn.response.retrieval_metrics.retrieved}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Avg Similarity:</span>{" "}
                      <span className="font-medium">
                        {turn.response.retrieval_metrics.average_similarity.toFixed(2)}
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-500">Highest Similarity:</span>{" "}
                      <span className="font-medium">
                        {turn.response.retrieval_metrics.highest_similarity.toFixed(2)}
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-500">Lowest Similarity:</span>{" "}
                      <span className="font-medium">
                        {turn.response.retrieval_metrics.lowest_similarity.toFixed(2)}
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-500">Precision@K:</span>{" "}
                      <span className="font-medium">
                        {(turn.response.retrieval_metrics.precision_at_k * 100).toFixed(0)}%
                      </span>
                    </div>
                    {turn.response.retrieval_metrics.retrieval_latency_ms && (
                      <div>
                        <span className="text-gray-500">Retrieval Latency:</span>{" "}
                        <span className="font-medium">
                          {turn.response.retrieval_metrics.retrieval_latency_ms.toFixed(0)}ms
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Confidence & Safety */}
              {turn.response && (
                <div className="mt-4 pt-4 border-t border-gray-100">
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="text-xs text-gray-400 uppercase tracking-wide mr-2">
                        Confidence:
                      </span>
                      <span className={`text-sm font-medium ${
                        turn.response.confidence === "High" ? "text-green-600" :
                        turn.response.confidence === "Medium" ? "text-yellow-600" :
                        turn.response.confidence === "Low" ? "text-orange-600" :
                        "text-gray-600"
                      }`}>
                        {turn.response.confidence}
                      </span>
                    </div>
                    <div>
                      <span className="text-xs text-gray-400 uppercase tracking-wide mr-2">
                        Safety Status:
                      </span>
                      <span className={`text-sm font-medium ${
                        turn.response.safety_status === "OK" ? "text-green-600" :
                        turn.response.safety_status.includes("REFUSED") ? "text-red-600" :
                        "text-gray-600"
                      }`}>
                        {turn.response.safety_status}
                      </span>
                    </div>
                  </div>
                </div>
              )}

              {/* Citations */}
              {turn.response?.citations && turn.response.citations.length > 0 && (
                <div className="mt-4 pt-4 border-t border-gray-100">
                  <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-3">
                    Citations
                  </p>
                  {turn.response.citations.map((citation, idx) => (
                    <div
                      key={idx}
                      className={idx > 0 ? "mt-3 pt-3 border-t border-gray-100" : ""}
                    >
                      <p className="font-medium text-gray-800">{citation.source}</p>
                      <p className="text-sm text-gray-500">{citation.section_title}</p>
                      <p className="text-xs text-gray-400 mt-1">
                        Page: {citation.page} · Chunk ID: {citation.chunk_id} · 
                        Similarity: {citation.similarity_score.toFixed(2)}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Error display */}
      {error && (
        <div className="mx-6 mb-4 bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-red-800 text-sm font-medium mb-2">Error: {error}</p>
          <button
            onClick={handleRetry}
            className="text-sm bg-red-600 text-white px-3 py-1.5 rounded hover:bg-red-700 transition-colors"
          >
            Retry
          </button>
        </div>
      )}

      {/* Input form */}
      <div className="p-4 border-t border-gray-200 bg-white">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(message);
          }}
          className="flex gap-2"
        >
          <input
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder={language === "Arabic" ? "اسأل سؤالاً طبياً عن السكر..." : "Ask a medical question about diabetes..."}
            className={`flex-1 border border-gray-300 rounded-xl px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent ${language === "Arabic" ? "rtl" : ""}`}
            disabled={busy}
            dir={language === "Arabic" ? "rtl" : "ltr"}
          />
          <button
            type="submit"
            disabled={busy}
            className="bg-blue-600 text-white px-5 py-2.5 rounded-xl hover:bg-blue-700 disabled:opacity-60 disabled:cursor-not-allowed transition-colors"
          >
            {busy ? (
              <span className="inline-block animate-spin">⏳</span>
            ) : (
              language === "Arabic" ? "إرسال" : "Send"
            )}
          </button>
        </form>
        <p className="text-xs text-gray-400 mt-2 text-center">
          {language === "Arabic" 
            ? "هذا النظام يقدم معلومات طبية بناءً على الإرشادات الرسمية. استشر طبيبك دائماً للحصول على نصيحة طبية شخصية."
            : "This system provides medical information based on official guidelines. Always consult your doctor for personal medical advice."
          }
        </p>
      </div>
    </div>
  );
}
