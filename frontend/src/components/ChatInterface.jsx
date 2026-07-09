import React, { useState, useRef, useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { sendMessage, pushUserMessage } from "../store/chatSlice";
import { loadInteractions } from "../store/interactionsSlice";

const SUGGESTIONS = [
  "I met Dr. Sharma today, discussed Cardiovax dosing for elderly patients, left 2 samples, she was positive and wants a follow-up in 2 weeks",
  "What's my history with this HCP?",
  "What should I do next with this HCP?",
  "Edit interaction 1, change sentiment to Positive",
];

export default function ChatInterface({ hcp }) {
  const dispatch = useDispatch();
  const { messages, sessionId, status } = useSelector((s) => s.chat);
  const [input, setInput] = useState("");
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  if (!hcp) {
    return <div className="empty-state">Choose an HCP from the left to start a chat log.</div>;
  }

  const handleSend = async (text) => {
    const msg = (text ?? input).trim();
    if (!msg) return;
    dispatch(pushUserMessage(msg));
    setInput("");
    await dispatch(sendMessage({ sessionId, message: msg }));
    dispatch(loadInteractions(hcp.id));
  };

  return (
    <div className="chat">
      <div className="chat-log">
        {messages.length === 0 && (
          <div className="chat-hint">
            Talk to the agent like a colleague — describe a visit, ask for an HCP's
            history, or ask what to do next. It can log, edit, and reason over
            interactions using its 5 tools.
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={"bubble bubble--" + m.role}>
            <div className="bubble-content">{m.content}</div>
            {m.toolCalls && m.toolCalls.length > 0 && (
              <div className="tool-trace">
                {m.toolCalls.map((tc, j) => (
                  <div key={j} className="tool-chip">
                    ⚙ {tc.tool}
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
        {status === "loading" && <div className="bubble bubble--assistant bubble--typing">Thinking…</div>}
        <div ref={bottomRef} />
      </div>

      <div className="chat-suggestions">
        {SUGGESTIONS.map((s, i) => (
          <button key={i} className="suggestion-chip" onClick={() => handleSend(s)}>
            {s.length > 42 ? s.slice(0, 42) + "…" : s}
          </button>
        ))}
      </div>

      <form
        className="chat-input-row"
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
      >
        <input
          type="text"
          placeholder={`Message about ${hcp.name}...`}
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button type="submit" className="primary-btn" disabled={status === "loading"}>
          Send
        </button>
      </form>
    </div>
  );
}
