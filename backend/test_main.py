import pytest
from fastapi.testclient import TestClient
from main import app


client = TestClient(app)


# -------------------------------------------------------------------
# BASIC HEALTH CHECK
# -------------------------------------------------------------------


def test_health_check():
    response = client.get("/")
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert "Lead Intelligence API is running" in body["data"]["message"]
    assert "request_id" in body


# -------------------------------------------------------------------
# MAIN PIPELINE TEST
# -------------------------------------------------------------------


def test_process_leads_valid_input():
    payload = {"urls": ["https://example.com"], "message_style": "professional"}

    response = client.post("/api/v1/leads/process", json=payload)

    # API should not crash
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert isinstance(body["data"], list)
    assert len(body["data"]) == 1

    lead = body["data"][0]

    # Core pipeline fields
    assert "website" in lead
    assert "score" in lead
    assert "qualification_label" in lead

    # Confidence-driven fields
    assert "scrape_confidence" in lead
    assert "email_confidence" in lead
    assert "enrichment_confidence" in lead

    # Outreach message
    assert "outreach_message" in lead
    assert "message_style" in lead
    assert "message_metadata" in lead


# -------------------------------------------------------------------
# INPUT VALIDATION
# -------------------------------------------------------------------


def test_process_leads_empty_urls():
    payload = {"urls": [], "message_style": "professional"}

    response = client.post("/api/v1/leads/process", json=payload)

    # Pydantic validation error
    assert response.status_code == 422


def test_invalid_message_style():
    payload = {"urls": ["https://example.com"], "message_style": "invalid_style"}

    response = client.post("/api/v1/leads/process", json=payload)

    # Should still succeed with default fallback behavior
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"


# -------------------------------------------------------------------
# ERROR RESILIENCE
# -------------------------------------------------------------------


def test_pipeline_graceful_failure():
    """
    Even if scraping fails, API should return a structured response.
    """
    payload = {
        "urls": ["https://this-domain-should-not-exist-123456.com"],
        "message_style": "short",
    }

    response = client.post("/api/v1/leads/process", json=payload)

    assert response.status_code == 200
    body = response.json()

    assert body["status"] == "success"
    assert isinstance(body["data"], list)
    assert len(body["data"]) == 1
