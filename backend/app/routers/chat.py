from fastapi import APIRouter, Depends
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.agent.graph import agent_app

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _load_history(db: Session, session_id: str):
    rows = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.session_id == session_id)
        .order_by(models.ChatMessage.created_at)
        .all()
    )
    messages = []
    for row in rows:
        if row.role == "user":
            messages.append(HumanMessage(content=row.content))
        elif row.role == "assistant":
            messages.append(AIMessage(content=row.content))
    return messages


@router.post("/message", response_model=schemas.ChatResponse)
def send_message(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    history = _load_history(db, payload.session_id)
    history.append(HumanMessage(content=payload.message))

    result = agent_app.invoke({"messages": history})
    out_messages = result["messages"]

    tool_calls = []
    reply = ""
    for msg in out_messages:
        if isinstance(msg, ToolMessage):
            tool_calls.append({"tool": msg.name, "result": msg.content})
        if isinstance(msg, AIMessage) and msg.content:
            reply = msg.content

    db.add(models.ChatMessage(session_id=payload.session_id, role="user", content=payload.message))
    db.add(models.ChatMessage(session_id=payload.session_id, role="assistant", content=reply))
    db.commit()

    return schemas.ChatResponse(session_id=payload.session_id, reply=reply, tool_calls=tool_calls)


@router.get("/history/{session_id}")
def get_history(session_id: str, db: Session = Depends(get_db)):
    rows = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.session_id == session_id)
        .order_by(models.ChatMessage.created_at)
        .all()
    )
    return [{"role": r.role, "content": r.content} for r in rows]
