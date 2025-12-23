import os
import re
import json
from typing import Dict, Optional

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate


# -------------------------------------------------------------------
# PUBLIC API
# -------------------------------------------------------------------


def enrich_company_data(lead_data: Dict) -> Dict:
    """
    Enrich lead with company-level attributes.

    Adds:
    - industry
    - employees
    - revenue_band
    - founded_year (optional)
    - enrichment_source
    - enrichment_confidence
    """

    lead = lead_data.copy()

    about_text = (lead.get("about_text") or "").lower()
    company_name = lead.get("company_name")

    heuristic_data = heuristic_enrichment(about_text)
    if heuristic_data["confidence"] >= 0.7:
        lead.update(heuristic_data["data"])
        lead["enrichment_source"] = "heuristic"
        lead["enrichment_confidence"] = heuristic_data["confidence"]
        return lead

    llm_data = llm_enrichment(lead)
    if llm_data:
        lead.update(llm_data)
        lead["enrichment_source"] = "llm"
        lead["enrichment_confidence"] = 0.8
        return lead

    # Controlled fallback
    lead["industry"] = lead.get("industry") or "Unknown"
    lead["employees"] = lead.get("employees", "Unknown")
    lead["revenue_band"] = lead.get("revenue_band", "Unknown")
    lead["enrichment_source"] = "none"
    lead["enrichment_confidence"] = 0.0

    return lead


# -------------------------------------------------------------------
# HEURISTIC ENRICHMENT
# -------------------------------------------------------------------


def heuristic_enrichment(about_text: str) -> Dict:
    """
    Rule-based enrichment using keyword analysis.
    Deterministic and explainable.
    """

    industry_keywords = {
        "Software": ["software", "saas", "platform", "cloud", "api"],
        "Consulting": ["consulting", "advisory", "services"],
        "E-commerce": ["ecommerce", "retail", "shop", "store"],
        "Finance": ["finance", "banking", "investment"],
        "Healthcare": ["health", "medical", "clinic"],
        "Marketing": ["marketing", "advertising", "growth"],
    }

    industry = None
    hits = 0

    for ind, keywords in industry_keywords.items():
        count = sum(1 for k in keywords if k in about_text)
        if count > hits:
            industry = ind
            hits = count

    employees = estimate_employee_band(about_text)
    revenue = estimate_revenue_band(employees)

    confidence = min(0.2 + (hits * 0.15), 0.9) if industry else 0.3

    return {
        "data": {
            "industry": industry or "Unknown",
            "employees": employees,
            "revenue_band": revenue,
        },
        "confidence": round(confidence, 2),
    }


def estimate_employee_band(text: str) -> str:
    if any(w in text for w in ["enterprise", "global", "worldwide"]):
        return "201-500"
    if any(w in text for w in ["startup", "early-stage"]):
        return "1-10"
    if any(w in text for w in ["growing", "scaling"]):
        return "11-50"
    return "Unknown"


def estimate_revenue_band(employees: str) -> str:
    mapping = {
        "1-10": "$0-1M",
        "11-50": "$1M-10M",
        "51-200": "$10M-50M",
        "201-500": "$50M-100M",
        "500+": "$100M+",
    }
    return mapping.get(employees, "Unknown")


# -------------------------------------------------------------------
# LLM ENRICHMENT
# -------------------------------------------------------------------


def llm_enrichment(lead: Dict) -> Optional[Dict]:
    """
    LLM-based enrichment (used only when heuristic signal is weak).
    """

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or not lead.get("about_text"):
        return None

    llm = ChatGroq(
        api_key=api_key, model="gemma2-9b-it", temperature=0.1, max_tokens=300
    )

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You extract structured company intelligence from text. "
                "Respond ONLY with valid JSON.",
            ),
            (
                "human",
                """
Company Name: {company_name}
Website: {website}
Description:
{about_text}

Return JSON with:
{
  "industry": "...",
  "employees": "1-10 | 11-50 | 51-200 | 201-500 | 500+",
  "revenue_band": "$0-1M | $1M-10M | $10M-50M | $50M-100M | $100M+"
}
         """,
            ),
        ]
    )

    try:
        chain = prompt | llm
        response = chain.invoke(
            {
                "company_name": lead.get("company_name", ""),
                "website": lead.get("website", ""),
                "about_text": lead.get("about_text", ""),
            }
        )

        content = response.content if hasattr(response, "content") else str(response)
        json_match = re.search(r"\{.*\}", content, re.DOTALL)
        if not json_match:
            return None

        parsed = json.loads(json_match.group())

        return {
            "industry": parsed.get("industry", "Unknown"),
            "employees": parsed.get("employees", "Unknown"),
            "revenue_band": parsed.get("revenue_band", "Unknown"),
        }

    except Exception:
        return None
