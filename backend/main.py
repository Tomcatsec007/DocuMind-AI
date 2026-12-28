
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.upload import router as upload_router
from backend.database import Base, engine
from backend import models
from backend.processing import router as processing_router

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
    return {"status": "healthy"}
