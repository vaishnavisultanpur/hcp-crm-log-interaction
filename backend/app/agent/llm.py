"""
Thin wrappers around the Groq-hosted LLM (gemma2-9b-it, with
llama-3.3-70b-versatile as a fallback for heavier reasoning) used inside
individual tools for summarization / entity extraction / recommendation.

Kept separate from graph.py so tools.py can import them without a circular
import back to the graph module.
"""

import json

from langchain_groq import ChatGroq

from app.config import settings


def _llm(model: str | None = None, temperature: float = 0.2) -> ChatGroq:
    return ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model=model or settings.GROQ_MODEL,
        temperature=temperature,
    )


EXTRACTION_PROMPT = """You are a life-sciences CRM assistant. Extract structured fields from a \
field representative's free-text notes about an interaction with a Healthcare Professional (HCP).

Return ONLY valid JSON with exactly these keys:
{{
  "interaction_type": "Visit" | "Call" | "Email" | "Conference",
  "topics_discussed": "short phrase summarizing clinical/product topics discussed",
  "products_discussed": ["list", "of", "product names"],
  "samples_provided": [{{"name": "product", "quantity": 1}}],
  "sentiment": "Positive" | "Neutral" | "Negative",
  "follow_up_date": "YYYY-MM-DD or null",
  "follow_up_notes": "what the follow-up should cover, or null",
  "summary": "one-sentence summary of the interaction"
}}

Notes:
{notes}
"""

NBA_PROMPT = """You are a life-sciences CRM assistant helping a pharmaceutical field \
representative prepare for their next engagement with a Healthcare Professional (HCP).

HCP: {hcp_name} (prescriber tier: {tier})
Recent interaction history:
{history}

In 2-3 sentences, suggest the single next best action the rep should take \
(e.g. what to discuss, what materials/samples to bring, timing), grounded in \
the history above. Be concrete and specific to a pharma sales context.
"""


def extract_interaction_entities(raw_notes: str) -> dict:
    llm = _llm(temperature=0.1)
    prompt = EXTRACTION_PROMPT.format(notes=raw_notes)
    response = llm.invoke(prompt)
    content = response.content.strip()
    # Guard against the model wrapping JSON in markdown fences.
    content = content.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Fall back to a minimal structure so the tool call never hard-fails.
        return {
            "interaction_type": "Visit",
            "topics_discussed": raw_notes[:200],
            "products_discussed": [],
            "samples_provided": [],
            "sentiment": "Neutral",
            "follow_up_date": None,
            "follow_up_notes": None,
            "summary": raw_notes[:150],
        }


def generate_next_best_action(hcp_name: str, tier: str, history: str) -> str:
    llm = _llm(model=settings.GROQ_FALLBACK_MODEL, temperature=0.4)
    prompt = NBA_PROMPT.format(hcp_name=hcp_name, tier=tier or "B", history=history)
    response = llm.invoke(prompt)
    return response.content.strip()
