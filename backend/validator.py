import os
import re
import requests
from typing import Dict, Optional
from urllib.parse import urlparse


HUNTER_API_URL = "https://api.hunter.io/v2/email-verifier"
HUNTER_DOMAIN_SEARCH_URL = "https://api.hunter.io/v2/domain-search"


# -------------------------------------------------------------------
# PUBLIC API
# -------------------------------------------------------------------


def validate_email(lead_data: Dict) -> Dict:
    """
    Generate and validate an email address for a lead.

    Adds:
    - email
    - valid_email (bool)
    - email_confidence (0.0–1.0)
    - email_source
    """

    lead = lead_data.copy()

    # 1. Try extracting email directly from scraped content
    extracted = extract_email_from_text(lead.get("contact"))
    if extracted:
        lead.update(_email_result(email=extracted, confidence=0.95, source="extracted"))
        return lead

    # 2. Generate email heuristically
    generated = generate_email(
        contact_name=lead.get("contact"), website=lead.get("website")
    )

    if generated:
        # Try validating generated email
        verified, confidence = verify_email(generated)
        lead.update(
            _email_result(email=generated, confidence=confidence, source="generated")
        )
        lead["valid_email"] = verified
        return lead

    # 3. Try domain search fallback
    domain = extract_domain(lead.get("website"))
    domain_email = search_domain_email(domain)
    if domain_email:
        lead.update(
            _email_result(email=domain_email, confidence=0.6, source="domain_search")
        )
        return lead

    # 4. No email found
    lead.update(_email_result(email=None, confidence=0.0, source="none"))
    return lead


# -------------------------------------------------------------------
# EMAIL EXTRACTION & GENERATION
# -------------------------------------------------------------------


def extract_email_from_text(text: Optional[str]) -> Optional[str]:
    if not text:
        return None

    match = re.search(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", text)
    return match.group(0) if match else None


def generate_email(
    contact_name: Optional[str], website: Optional[str]
) -> Optional[str]:
    """
    Generate a likely email using common corporate patterns.
    """
    if not contact_name or not website:
        return None

    domain = extract_domain(website)
    if not domain:
        return None

    name_parts = re.findall(r"[A-Za-z]+", contact_name.lower())
    if not name_parts:
        return None

    first = name_parts[0]
    last = name_parts[-1] if len(name_parts) > 1 else ""

    patterns = [
        f"{first}.{last}@{domain}" if last else None,
        f"{first}{last}@{domain}" if last else None,
        f"{first[0]}{last}@{domain}" if last else None,
        f"{first}@{domain}",
    ]

    for email in patterns:
        if email:
            return email

    return None


# -------------------------------------------------------------------
# EMAIL VERIFICATION
# -------------------------------------------------------------------


def verify_email(email: str) -> (bool, float):
    """
    Verify email using Hunter.io if available.
    Returns (is_valid, confidence_score)
    """
    api_key = os.getenv("HUNTER_API_KEY")

    if not api_key:
        # Heuristic-only confidence
        return basic_email_check(email), 0.5

    try:
        response = requests.get(
            HUNTER_API_URL, params={"email": email, "api_key": api_key}, timeout=10
        )

        if response.status_code != 200:
            return False, 0.4

        result = response.json().get("data", {})
        status = result.get("result")

        if status == "deliverable":
            return True, 0.95
        if status == "risky":
            return True, 0.7

        return False, 0.3

    except Exception:
        return False, 0.4


def basic_email_check(email: str) -> bool:
    return "@" in email and "." in email.split("@")[-1] and len(email) < 255


# -------------------------------------------------------------------
# DOMAIN SEARCH FALLBACK
# -------------------------------------------------------------------


def search_domain_email(domain: Optional[str]) -> Optional[str]:
    api_key = os.getenv("HUNTER_API_KEY")
    if not api_key or not domain:
        return None

    try:
        response = requests.get(
            HUNTER_DOMAIN_SEARCH_URL,
            params={"domain": domain, "api_key": api_key, "limit": 1},
            timeout=10,
        )

        if response.status_code != 200:
            return None

        emails = response.json().get("data", {}).get("emails", [])
        if emails:
            return emails[0].get("value")

    except Exception:
        pass

    return None


# -------------------------------------------------------------------
# UTILITIES
# -------------------------------------------------------------------


def extract_domain(url_or_domain: Optional[str]) -> Optional[str]:
    if not url_or_domain:
        return None

    if "." in url_or_domain and not url_or_domain.startswith(("http://", "https://")):
        domain = url_or_domain
    else:
        try:
            parsed = urlparse(
                url_or_domain
                if url_or_domain.startswith(("http://", "https://"))
                else f"https://{url_or_domain}"
            )
            domain = parsed.netloc
        except Exception:
            return None

    domain = domain.lower().replace("www.", "")
    return domain if "." in domain else None


def _email_result(email: Optional[str], confidence: float, source: str) -> Dict:
    return {
        "email": email,
        "valid_email": confidence >= 0.6,
        "email_confidence": round(confidence, 2),
        "email_source": source,
    }
