"""Application entry point.  Run:  uvicorn main:app --reload"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import models  # noqa: F401  (registers the tables)
from database import Base, engine
from routes.interview import router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="InterviewAce AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(router)


@app.get("/", tags=["General"])
def root():
    return {"message": "Welcome to the InterviewAce AI backend.", "docs": "/docs"}
