from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import hcps, interactions, chat
from app import models  # noqa: F401 - ensures models are registered before create_all

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI-First CRM · HCP Module API",
    description="Backend for the Log Interaction Screen (structured form + LangGraph chat agent).",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(hcps.router)
app.include_router(interactions.router)
app.include_router(chat.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/seed")
def seed_demo_data():
    """Convenience endpoint to seed a couple of demo HCPs for testing/demo videos."""
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        if db.query(models.HCP).count() == 0:
            db.add_all(
                [
                    models.HCP(name="Dr. Ananya Sharma", specialty="Cardiology", hospital="Fortis Hospital", tier="A"),
                    models.HCP(name="Dr. Rohan Mehta", specialty="Endocrinology", hospital="Apollo Clinic", tier="B"),
                    models.HCP(name="Dr. Kavita Rao", specialty="Oncology", hospital="Manipal Hospital", tier="A"),
                ]
            )
            db.commit()
        return {"status": "seeded"}
    finally:
        db.close()
