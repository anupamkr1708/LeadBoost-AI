from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from typing import List
from uuid import uuid4
import time

from orchestrator import LeadOrchestrator
from messenger import generate_message


# -------------------------------------------------------------------
# APP INITIALIZATION
# -------------------------------------------------------------------

app = FastAPI(
    title="Lead Intelligence API",
    version="1.0.0",
    description="AI-powered lead discovery, enrichment, scoring, and outreach",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = LeadOrchestrator(max_workers=5)

ALLOWED_MESSAGE_STYLES = {"professional", "friendly", "short"}


# -------------------------------------------------------------------
# REQUEST MODELS
# -------------------------------------------------------------------


class LeadRequest(BaseModel):
    urls: List[str] = Field(..., min_items=1, example=["https://example.com"])
    message_style: str = Field(
        default="professional",
        description="professional | friendly | short",
    )

    @field_validator("message_style")
    @classmethod
    def validate_message_style(cls, v: str) -> str:
        if v not in ALLOWED_MESSAGE_STYLES:
            return "professional"
        return v


# -------------------------------------------------------------------
# RESPONSE HELPERS
# -------------------------------------------------------------------


def success_response(request_id: str, data):
    return {
        "request_id": request_id,
        "status": "success",
        "data": data,
    }


def error_response(request_id: str, message: str):
    return {
        "request_id": request_id,
        "status": "error",
        "message": message,
    }


# -------------------------------------------------------------------
# MIDDLEWARE
# -------------------------------------------------------------------


@app.middleware("http")
async def add_request_context(request: Request, call_next):
    request.state.request_id = str(uuid4())
    start_time = time.time()

    response = await call_next(request)

    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["X-Response-Time-ms"] = str(int((time.time() - start_time) * 1000))

    return response


# -------------------------------------------------------------------
# ROUTES
# -------------------------------------------------------------------


@app.get("/")
def health_check(request: Request):
    return success_response(
        request.state.request_id,
        {"message": "Lead Intelligence API is running"},
    )


@app.post("/api/v1/leads/process")
async def process_leads(payload: LeadRequest, request: Request):
    try:
        leads = await orchestrator.process_bulk(payload.urls)

        enriched_leads = []

        for lead in leads:
            # Generate outreach message
            lead = generate_message(lead, payload.message_style)

            # -----------------------------
            # Schema normalization (IMPORTANT)
            # -----------------------------
            lead.setdefault("score", 0)
            lead.setdefault("qualification_label", "Insufficient Data")

            # Optional pipeline visibility (debug / analytics)
            lead["_pipeline_status"] = {
                "scrape_confidence": lead.get("scrape_confidence", 0),
                "email_confidence": lead.get("email_confidence", 0),
                "enrichment_source": lead.get("enrichment_source", "none"),
                "message_style": lead.get("message_style"),
            }

            enriched_leads.append(lead)

        return success_response(request.state.request_id, enriched_leads)

    except Exception as e:
        # Loggable, traceable error response
        raise HTTPException(
            status_code=500,
            detail=error_response(
                request.state.request_id,
                "Internal server error",
            ),
        )


# -------------------------------------------------------------------
# SHUTDOWN
# -------------------------------------------------------------------


@app.on_event("shutdown")
def shutdown_event():
    orchestrator.close()
