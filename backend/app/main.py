import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, spaces, timetable

app = FastAPI(
    title="Campus Companion API",
    description="Backend API for Campus Companion",
    version="1.0.0",
)

origins = [
    o.strip()
    for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(spaces.router)
app.include_router(spaces.subjects_router)
app.include_router(timetable.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}