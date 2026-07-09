import React, { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { loadHCPs, selectHCP } from "./store/hcpsSlice";
import { loadInteractions } from "./store/interactionsSlice";
import StructuredForm from "./components/StructuredForm.jsx";
import ChatInterface from "./components/ChatInterface.jsx";
import InteractionTimeline from "./components/InteractionTimeline.jsx";

export default function App() {
  const dispatch = useDispatch();
  const { items: hcps, selectedId } = useSelector((s) => s.hcps);
  const [mode, setMode] = useState("form"); // 'form' | 'chat'

  useEffect(() => {
    dispatch(loadHCPs());
  }, [dispatch]);

  useEffect(() => {
    if (selectedId) dispatch(loadInteractions(selectedId));
  }, [dispatch, selectedId]);

  const activeHCP = hcps.find((h) => h.id === selectedId);

  return (
    <div className="app-shell">
      <aside className="rail">
        <div className="rail-brand">
          <span className="rail-brand-mark">HCP</span>
          <span className="rail-brand-name">Log Interaction</span>
        </div>
        <div className="rail-section-label">Your HCPs</div>
        <div className="rail-list">
          {hcps.map((h) => (
            <button
              key={h.id}
              className={"rail-item" + (h.id === selectedId ? " rail-item--active" : "")}
              onClick={() => dispatch(selectHCP(h.id))}
            >
              <span className={`tier-dot tier-${h.tier || "B"}`} />
              <span className="rail-item-text">
                <span className="rail-item-name">{h.name}</span>
                <span className="rail-item-meta">{h.specialty || "—"}</span>
              </span>
            </button>
          ))}
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <div className="eyebrow">Field Rep Console</div>
            <h1>{activeHCP ? activeHCP.name : "Select an HCP"}</h1>
            {activeHCP && (
              <div className="subtext">
                {activeHCP.specialty} · {activeHCP.hospital}
              </div>
            )}
          </div>
          <div className="mode-toggle">
            <button
              className={mode === "form" ? "toggle-btn toggle-btn--active" : "toggle-btn"}
              onClick={() => setMode("form")}
            >
              Structured Form
            </button>
            <button
              className={mode === "chat" ? "toggle-btn toggle-btn--active" : "toggle-btn"}
              onClick={() => setMode("chat")}
            >
              AI Chat
            </button>
          </div>
        </header>

        <div className="content-grid">
          <section className="panel">
            {mode === "form" ? (
              <StructuredForm hcp={activeHCP} />
            ) : (
              <ChatInterface hcp={activeHCP} />
            )}
          </section>
          <section className="panel panel--timeline">
            <InteractionTimeline hcpId={selectedId} />
          </section>
        </div>
      </main>
    </div>
  );
}
