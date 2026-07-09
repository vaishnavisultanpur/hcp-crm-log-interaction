import datetime as dt

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.database import Base


class HCP(Base):
    """A Healthcare Professional (doctor, pharmacist, etc.) tracked by the CRM."""

    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    specialty = Column(String(120), nullable=True)
    hospital = Column(String(160), nullable=True)
    email = Column(String(160), nullable=True)
    phone = Column(String(40), nullable=True)
    tier = Column(String(20), default="B")  # A/B/C prescriber tier
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    interactions = relationship(
        "Interaction", back_populates="hcp", cascade="all, delete-orphan"
    )


class Interaction(Base):
    """A single logged interaction between a field rep and an HCP."""

    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=False)
    rep_name = Column(String(120), default="Field Rep")

    interaction_type = Column(String(40), default="Visit")  # Visit / Call / Email / Conference
    interaction_date = Column(DateTime, default=dt.datetime.utcnow)

    topics_discussed = Column(Text, nullable=True)
    products_discussed = Column(JSON, default=list)
    samples_provided = Column(JSON, default=list)  # [{name, quantity}]
    notes = Column(Text, nullable=True)

    sentiment = Column(String(20), nullable=True)  # Positive / Neutral / Negative
    follow_up_date = Column(DateTime, nullable=True)
    follow_up_notes = Column(Text, nullable=True)

    source = Column(String(20), default="form")  # "form" or "chat"
    ai_summary = Column(Text, nullable=True)

    created_at = Column(DateTime, default=dt.datetime.utcnow)
    updated_at = Column(DateTime, default=dt.datetime.utcnow, onupdate=dt.datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")


class ChatMessage(Base):
    """Persisted chat turns per conversation session, for the LangGraph agent's memory."""

    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), index=True, nullable=False)
    role = Column(String(20), nullable=False)  # user / assistant / tool
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
