
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.upload import router as upload_router
from backend.database import Base, engine
from backend import models
from backend.processing import router as processing_router
from sqlalchemy import inspect, text

app = FastAPI(
    title="DocuMind AI",
    description="Intelligent Document Processing and Financial Verification Platform",
    version="1.0.0"
)

# Allow the React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

# Lightweight SQLite migrations for existing local installations.
def migrate_sqlite_schema():
    inspector = inspect(engine)
    with engine.begin() as connection:
        if "documents" in inspector.get_table_names():
            columns = {c["name"] for c in inspector.get_columns("documents")}
            if "extracted_text" not in columns:
                connection.execute(text("ALTER TABLE documents ADD COLUMN extracted_text TEXT"))
            if "processing_error" not in columns:
                connection.execute(text("ALTER TABLE documents ADD COLUMN processing_error TEXT"))
        if "invoices" in inspector.get_table_names():
            columns = {c["name"] for c in inspector.get_columns("invoices")}
            if "extraction_method" not in columns:
                connection.execute(text("ALTER TABLE invoices ADD COLUMN extraction_method VARCHAR(40) NOT NULL DEFAULT 'rules'"))

migrate_sqlite_schema()

app.include_router(upload_router)
app.include_router(processing_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to DocuMind AI!",
        "status": "running",
        "project": "Intelligent Document Processing Platform"
    }


@app.get("/health")
def health_check():
    from backend.ai.local_ollama import ollama_available, OLLAMA_MODEL, OLLAMA_EMBED_MODEL
    return {
        "status": "healthy",
        "database": "connected",
        "local_ollama_available": ollama_available(),
        "local_extraction_model": OLLAMA_MODEL,
        "local_embedding_model": OLLAMA_EMBED_MODEL
    }
