import React from "react";
import { useSelector } from "react-redux";

export default function InteractionTimeline({ hcpId }) {
  const { items } = useSelector((s) => s.interactions);

  if (!hcpId) {
    return null;
  }

  return (
    <div className="timeline">
      <div className="timeline-header">Interaction History</div>
      {items.length === 0 && <div className="empty-state empty-state--small">No interactions logged yet.</div>}
      <div className="timeline-list">
        {items.map((i) => (
          <div key={i.id} className="timeline-item">
            <div className="timeline-item-top">
              <span className="pill">{i.interaction_type}</span>
              {i.sentiment && <span className={`pill pill--${i.sentiment.toLowerCase()}`}>{i.sentiment}</span>}
              <span className="timeline-date">{new Date(i.interaction_date).toLocaleDateString()}</span>
            </div>
            <div className="timeline-item-topics">{i.topics_discussed || "—"}</div>
            {i.ai_summary && <div className="timeline-item-summary">{i.ai_summary}</div>}
            {i.follow_up_date && (
              <div className="timeline-item-followup">
                Follow-up: {new Date(i.follow_up_date).toLocaleDateString()}
                {i.follow_up_notes ? ` — ${i.follow_up_notes}` : ""}
              </div>
            )}
            <div className="timeline-item-id">#{i.id} · logged via {i.source}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
