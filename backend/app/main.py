from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import engine, Base
from app.routes import auth, upload, preferences, generate, export, admin, chat

settings = get_settings()

app = FastAPI(
    title="StudyPlanner API",
    description="SaaS pour la génération d'emploi du temps d'étude personnalisé",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables
Base.metadata.create_all(bind=engine)

# Routes
app.include_router(auth.router)
app.include_router(upload.router)
app.include_router(preferences.router)
app.include_router(generate.router)
app.include_router(export.router)
app.include_router(admin.router)
app.include_router(chat.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
