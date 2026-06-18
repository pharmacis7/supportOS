"""FastAPI gateway — two endpoints, intentionally minimal.

  POST /resolve   — process a ticket (optionally API-key protected)
  GET  /metrics   — aggregated dashboard KPIs (always public)
"""
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .config import settings
from .metrics import summary
from .operator import handle

app = FastAPI(title="Support Operator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.allowed_origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)


def verify_api_key(x_api_key: str = Header(default="")):
    if settings.api_key and x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


class Ticket(BaseModel):
    question: str


@app.post("/resolve", dependencies=[Depends(verify_api_key)])
def resolve(ticket: Ticket) -> dict:
    return handle(ticket.question, live=True)


@app.get("/metrics")
def metrics() -> dict:
    return summary()
