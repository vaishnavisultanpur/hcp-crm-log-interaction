import React, { useState } from "react";
import { useDispatch } from "react-redux";
import { submitInteraction } from "../store/interactionsSlice";

const INTERACTION_TYPES = ["Visit", "Call", "Email", "Conference"];
const SENTIMENTS = ["Positive", "Neutral", "Negative"];

const EMPTY = {
  interaction_type: "Visit",
  topics_discussed: "",
  products_discussed: "",
  samples_provided: "",
  notes: "",
  sentiment: "Neutral",
  follow_up_date: "",
  follow_up_notes: "",
};

export default function StructuredForm({ hcp }) {
  const dispatch = useDispatch();
  const [form, setForm] = useState(EMPTY);
  const [submitting, setSubmitting] = useState(false);
  const [confirmation, setConfirmation] = useState(null);

  if (!hcp) {
    return <div className="empty-state">Choose an HCP from the left to log an interaction.</div>;
  }

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setConfirmation(null);
    try {
      const payload = {
        hcp_id: hcp.id,
        interaction_type: form.interaction_type,
        topics_discussed: form.topics_discussed,
        products_discussed: form.products_discussed
          ? form.products_discussed.split(",").map((s) => s.trim()).filter(Boolean)
          : [],
        samples_provided: form.samples_provided
          ? form.samples_provided.split(",").map((s) => ({ name: s.trim(), quantity: 1 })).filter((s) => s.name)
          : [],
        notes: form.notes,
        sentiment: form.sentiment,
        follow_up_date: form.follow_up_date ? new Date(form.follow_up_date).toISOString() : null,
        follow_up_notes: form.follow_up_notes,
        source: "form",
      };
      const result = await dispatch(submitInteraction(payload)).unwrap();
      setConfirmation(`Interaction #${result.id} logged for ${hcp.name}.`);
      setForm(EMPTY);
    } catch (err) {
      setConfirmation("Something went wrong logging this interaction. Check the backend is running.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form className="log-form" onSubmit={handleSubmit}>
      <div className="form-row">
        <label>Interaction type</label>
        <div className="segmented">
          {INTERACTION_TYPES.map((t) => (
            <button
              type="button"
              key={t}
              className={"segmented-opt" + (form.interaction_type === t ? " segmented-opt--active" : "")}
              onClick={() => setForm({ ...form, interaction_type: t })}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      <div className="form-row">
        <label htmlFor="topics">Topics discussed</label>
        <input
          id="topics"
          type="text"
          placeholder="e.g. Cardiovax dosing for elderly patients"
          value={form.topics_discussed}
          onChange={update("topics_discussed")}
          required
        />
      </div>

      <div className="form-row form-row--split">
        <div>
          <label htmlFor="products">Products discussed</label>
          <input
            id="products"
            type="text"
            placeholder="Comma separated, e.g. Cardiovax, Nefrolyte"
            value={form.products_discussed}
            onChange={update("products_discussed")}
          />
        </div>
        <div>
          <label htmlFor="samples">Samples provided</label>
          <input
            id="samples"
            type="text"
            placeholder="Comma separated product names"
            value={form.samples_provided}
            onChange={update("samples_provided")}
          />
        </div>
      </div>

      <div className="form-row">
        <label htmlFor="notes">Notes</label>
        <textarea
          id="notes"
          rows={3}
          placeholder="Any additional context from the conversation..."
          value={form.notes}
          onChange={update("notes")}
        />
      </div>

      <div className="form-row form-row--split">
        <div>
          <label>Sentiment</label>
          <div className="segmented">
            {SENTIMENTS.map((s) => (
              <button
                type="button"
                key={s}
                className={"segmented-opt" + (form.sentiment === s ? " segmented-opt--active" : "")}
                onClick={() => setForm({ ...form, sentiment: s })}
              >
                {s}
              </button>
            ))}
          </div>
        </div>
        <div>
          <label htmlFor="followup">Follow-up date</label>
          <input id="followup" type="date" value={form.follow_up_date} onChange={update("follow_up_date")} />
        </div>
      </div>

      <div className="form-row">
        <label htmlFor="followupnotes">Follow-up notes</label>
        <input
          id="followupnotes"
          type="text"
          placeholder="What should the next touchpoint cover?"
          value={form.follow_up_notes}
          onChange={update("follow_up_notes")}
        />
      </div>

      <button type="submit" className="primary-btn" disabled={submitting}>
        {submitting ? "Logging…" : "Log Interaction"}
      </button>

      {confirmation && <div className="confirmation">{confirmation}</div>}
    </form>
  );
}
