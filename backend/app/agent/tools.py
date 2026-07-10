"""
LangGraph tools for the HCP Interaction agent.

Each tool is a discrete, sales-relevant action the agent can take on behalf of a
field representative. Tools read/write the CRM database directly (through a
SQLAlchemy session opened per-call) so the agent can be dropped into any graph
or React-agent runtime.

Two tools use the LLM internally (log_interaction for summarization/entity
extraction, suggest_next_best_action for reasoning over history) - the model
used is imported lazily from app.agent.llm to avoid circular imports.
"""

import datetime as dt
import json
from typing import Optional, List

from langchain_core.tools import tool

from app.database import SessionLocal
from app.models import HCP, Interaction


def _db():
    return SessionLocal()


# ---------------------------------------------------------------------------
# Tool 1: Log Interaction
# ---------------------------------------------------------------------------
@tool
def log_interaction(
    hcp_name: str,
    raw_notes: str,
    interaction_type: str = "Visit",
    rep_name: str = "Field Rep",
) -> str:
    """Log a new interaction with a Healthcare Professional (HCP).

    Use this when the rep describes a visit, call, or email they just had with
    a doctor in free-text (e.g. "I met Dr. Sharma today, discussed Cardiovax
    dosing, left 2 samples, she wants a follow-up next month"). This tool
    resolves the HCP by name, runs the raw notes through the LLM to extract
    structured fields (topics discussed, products mentioned, samples given,
    sentiment, follow-up date), and persists a new Interaction row.

    Args:
        hcp_name: Name of the HCP the interaction was with.
        raw_notes: Free-text description of what happened during the interaction.
        interaction_type: One of Visit, Call, Email, Conference.
        rep_name: Name of the field representative logging the interaction.
    """
    from app.agent.llm import extract_interaction_entities

    db = _db()
    try:
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()
        if not hcp:
            hcp = HCP(name=hcp_name)
            db.add(hcp)
            db.commit()
            db.refresh(hcp)

        extracted = extract_interaction_entities(raw_notes)

        interaction = Interaction(
            hcp_id=hcp.id,
            rep_name=rep_name,
            interaction_type=extracted.get("interaction_type", interaction_type),
            interaction_date=dt.datetime.utcnow(),
            topics_discussed=extracted.get("topics_discussed"),
            products_discussed=extracted.get("products_discussed", []),
            samples_provided=extracted.get("samples_provided", []),
            notes=raw_notes,
            sentiment=extracted.get("sentiment"),
            follow_up_date=_parse_date(extracted.get("follow_up_date")),
            follow_up_notes=extracted.get("follow_up_notes"),
            source="chat",
            ai_summary=extracted.get("summary"),
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        return json.dumps(
            {
                "status": "logged",
                "interaction_id": interaction.id,
                "hcp": hcp.name,
                "summary": interaction.ai_summary,
                "sentiment": interaction.sentiment,
                "follow_up_date": str(interaction.follow_up_date) if interaction.follow_up_date else None,
            }
        )
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 2: Edit Interaction
# ---------------------------------------------------------------------------
@tool
def edit_interaction(
    interaction_id: int | str,
    field: str,
    new_value: str,
) -> str:
    """Edit a single field of an already-logged interaction.

    Use this when the rep wants to correct or update something they logged
    earlier, e.g. "actually change the sample count for interaction 12 to 5"
    or "update the sentiment on my last log with Dr. Sharma to Positive".

    Args:
        interaction_id: The numeric ID of the interaction to edit.
        field: Which field to update. One of: topics_discussed, notes,
            sentiment, interaction_type, follow_up_notes, follow_up_date.
        new_value: The new value for that field (plain text; dates as YYYY-MM-DD).
    """
    interaction_id = int(interaction_id)
    
    allowed_fields = {
        "topics_discussed",
        "notes",
        "sentiment",
        "interaction_type",
        "follow_up_notes",
        "follow_up_date",
    }
    if field not in allowed_fields:
        return json.dumps({"status": "error", "message": f"Field '{field}' is not editable."})

    db = _db()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return json.dumps({"status": "error", "message": f"No interaction with id {interaction_id}."})

        if field == "follow_up_date":
            setattr(interaction, field, _parse_date(new_value))
        else:
            setattr(interaction, field, new_value)

        interaction.updated_at = dt.datetime.utcnow()
        db.commit()
        db.refresh(interaction)

        return json.dumps(
            {
                "status": "updated",
                "interaction_id": interaction.id,
                "field": field,
                "new_value": new_value,
            }
        )
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 3: Get HCP History
# ---------------------------------------------------------------------------
@tool
def get_hcp_history(hcp_name: str, limit: int | str = 5) -> str:
    """Retrieve the most recent logged interactions for a given HCP.

    Use this to give the rep (or yourself, before logging a new interaction)
    context on prior conversations with a doctor - what was discussed last
    time, what samples were left, what the sentiment trend looks like.

    Args:
        hcp_name: Name of the HCP to look up.
        limit: Max number of past interactions to return (default 5).
    """
    limit = int(limit)
    db = _db()
    try:
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()
        if not hcp:
            return json.dumps({"status": "not_found", "message": f"No HCP found matching '{hcp_name}'."})

        interactions = (
            db.query(Interaction)
            .filter(Interaction.hcp_id == hcp.id)
            .order_by(Interaction.interaction_date.desc())
            .limit(limit)
            .all()
        )

        history = [
            {
                "id": i.id,
                "date": str(i.interaction_date),
                "type": i.interaction_type,
                "topics": i.topics_discussed,
                "sentiment": i.sentiment,
                "follow_up_date": str(i.follow_up_date) if i.follow_up_date else None,
            }
            for i in interactions
        ]
        return json.dumps({"status": "ok", "hcp": hcp.name, "tier": hcp.tier, "history": history})
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 4: Schedule Follow-up
# ---------------------------------------------------------------------------
@tool
def schedule_followup(interaction_id: int | str, follow_up_date: str, follow_up_notes: str = "") -> str:
    """Attach or update a follow-up reminder on a logged interaction.

    Use this when the rep says something like "remind me to follow up with
    Dr. Sharma about the trial data in two weeks".

    Args:
        interaction_id: The interaction this follow-up is attached to.
        follow_up_date: The follow-up date, format YYYY-MM-DD.
        follow_up_notes: What the follow-up should cover.
    """
    interaction_id = int(interaction_id)
    db = _db()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return json.dumps({"status": "error", "message": f"No interaction with id {interaction_id}."})

        interaction.follow_up_date = _parse_date(follow_up_date)
        if follow_up_notes:
            interaction.follow_up_notes = follow_up_notes
        db.commit()

        return json.dumps(
            {
                "status": "scheduled",
                "interaction_id": interaction.id,
                "follow_up_date": follow_up_date,
                "follow_up_notes": follow_up_notes,
            }
        )
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 5: Suggest Next Best Action
# ---------------------------------------------------------------------------
@tool
def suggest_next_best_action(hcp_name: str) -> str:
    """Suggest the next best engagement action for an HCP based on their history.

    Use this when the rep asks something like "what should I do next with
    Dr. Sharma?" or before a visit to prep talking points. Uses the LLM to
    reason over the HCP's tier and recent interaction history.

    Args:
        hcp_name: Name of the HCP to analyze.
    """
    from app.agent.llm import generate_next_best_action

    db = _db()
    try:
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()
        if not hcp:
            return json.dumps({"status": "not_found", "message": f"No HCP found matching '{hcp_name}'."})

        interactions = (
            db.query(Interaction)
            .filter(Interaction.hcp_id == hcp.id)
            .order_by(Interaction.interaction_date.desc())
            .limit(5)
            .all()
        )
        history_text = "\n".join(
            f"- {i.interaction_date}: {i.interaction_type}, topics: {i.topics_discussed}, "
            f"sentiment: {i.sentiment}"
            for i in interactions
        ) or "No prior interactions on record."

        suggestion = generate_next_best_action(hcp.name, hcp.tier, history_text)
        return json.dumps({"status": "ok", "hcp": hcp.name, "suggestion": suggestion})
    finally:
        db.close()


def _parse_date(value: Optional[str]) -> Optional[dt.datetime]:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%d-%m-%Y"):
        try:
            return dt.datetime.strptime(value, fmt)
        except (ValueError, TypeError):
            continue
    return None


ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    get_hcp_history,
    schedule_followup,
    suggest_next_best_action,
]
