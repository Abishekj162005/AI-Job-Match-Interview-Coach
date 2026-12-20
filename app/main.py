"""Application factory and route registration for CareerPilot."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers import interview, pages, resume

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="AI Job Match & Interview Coach",
    description="Resume-to-job matching and Gemini-powered interview practice.",
    version="2.0.0",
)

# The frontend and API are served from the same origin. CORS remains open for
# compatibility with local testing and future separate frontend hosting.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(pages.router)
app.include_router(resume.router)
app.include_router(interview.router)
