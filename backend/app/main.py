
from fastapi import FastAPI

app = FastAPI(
    title="Campus Companion API",
    description="Backend API for Campus Companion",
    version="1.0.0"
)


@app.get("/health")
def health_check():
    return {"status": "ok"}
