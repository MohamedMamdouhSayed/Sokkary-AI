import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import { LanguageProvider } from "./context/LanguageContext";
import { EvidenceProvider } from "./context/EvidenceContext";
import { ConversationsProvider } from "./context/ConversationsContext";
import "./styles/index.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <LanguageProvider>
      <ConversationsProvider>
        <EvidenceProvider>
          <App />
        </EvidenceProvider>
      </ConversationsProvider>
    </LanguageProvider>
  </React.StrictMode>
);
