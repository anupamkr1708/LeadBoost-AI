import re
from typing import Dict, Optional
from urllib.parse import urlparse

from js_scraper import scrape_with_js


# -------------------------------------------------------------------
# MAIN ENTRY
# -------------------------------------------------------------------


def scrape_company(url: str) -> Dict:
    """
    Production-grade company scraper using JS runtime signals.

    - Uses Playwright output (signals dict)
    - No HTML parsing mismatch
    - Honest confidence scoring
    """

    normalized_url = normalize_url(url)
    signals = scrape_with_js(normalized_url)

    if not signals:
        return _empty_result(normalized_url, error="js_scrape_failed")

    company_name = extract_company_name(signals, normalized_url)
    about_text = extract_about_text(signals)
    industry = infer_industry(signals)
    linkedin_url = extract_linkedin_url(signals)
    contact = extract_contact_person(signals)
    phone = extract_phone(signals)
    address = extract_address(signals)

    scrape_confidence = calculate_scrape_confidence(company_name, about_text, industry)

    return {
        "company_name": company_name,
        "website": normalized_url,
        "about_text": about_text,
        "industry": industry,
        "address": address,
        "phone": phone,
        "contact": contact,
        "linkedin_url": linkedin_url,
        "bbb_rating": None,
        "scrape_confidence": scrape_confidence,
        "_scrape_meta": {
            "source": "playwright_js",
            "signals_used": list(signals.keys()),
            "confidence_reason": explain_confidence(company_name, about_text, industry),
        },
    }


# -------------------------------------------------------------------
# SIGNAL EXTRACTION
# -------------------------------------------------------------------


def extract_company_name(signals: Dict, url: str) -> Optional[str]:
    title = signals.get("title")
    if title:
        return title.split("|")[0].split("-")[0].strip()

    domain = urlparse(url).netloc.replace("www.", "")
    return domain.split(".")[0].title()


def extract_about_text(signals: Dict) -> Optional[str]:
    for key in ("og_description", "meta_description"):
        text = signals.get(key)
        if text and len(text) > 60:
            return clean_text(text)

    text_sample = signals.get("text_sample")
    if text_sample and len(text_sample) > 200:
        return clean_text(text_sample[:500])

    return None


# -------------------------------------------------------------------
# INDUSTRY INFERENCE (IMPORTANT)
# -------------------------------------------------------------------

INDUSTRY_KEYWORDS = {
    "fintech": ["payment", "bank", "financial", "card", "money"],
    "saas": ["software", "platform", "cloud", "api"],
    "ecommerce": ["shop", "store", "commerce", "retail"],
    "marketing": ["marketing", "seo", "ads", "growth"],
    "healthcare": ["health", "medical", "patient"],
    "education": ["education", "learning", "training"],
}


def infer_industry(signals: Dict) -> Optional[str]:
    """
    Heuristic industry inference from description text.
    This is how real systems do it.
    """
    text = (
        signals.get("og_description")
        or signals.get("meta_description")
        or signals.get("text_sample")
        or ""
    ).lower()

    for industry, keywords in INDUSTRY_KEYWORDS.items():
        if any(k in text for k in keywords):
            return industry.capitalize()

    return None


# -------------------------------------------------------------------
# CONTACT EXTRACTION (FIXED REGEX)
# -------------------------------------------------------------------


def extract_linkedin_url(signals: Dict) -> Optional[str]:
    for link in signals.get("links", []):
        if "linkedin.com/company" in link.lower():
            return link
    return None


def extract_contact_person(signals: Dict) -> Optional[str]:
    text = signals.get("text_sample", "")
    match = re.search(
        r"([A-Z][a-z]+\s[A-Z][a-z]+)\s*,?\s" r"(CEO|Founder|Chief Executive Officer)",
        text,
    )
    return match.group(1) if match else None


def extract_phone(signals: Dict) -> Optional[str]:
    text = signals.get("text_sample", "")
    match = re.search(
        r"(\+?\d{1,2}\s?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}",
        text,
    )
    return match.group(0) if match else None


def extract_address(signals: Dict) -> Optional[str]:
    text = signals.get("text_sample", "")
    match = re.search(
        r"\d{1,5}\s+\w+(?:\s\w+){0,4}\s" r"(Street|St|Road|Rd|Avenue|Ave|Blvd|Lane|Ln)",
        text,
        re.IGNORECASE,
    )
    return match.group(0) if match else None


# -------------------------------------------------------------------
# CONFIDENCE
# -------------------------------------------------------------------


def calculate_scrape_confidence(
    company_name: Optional[str],
    about_text: Optional[str],
    industry: Optional[str],
) -> float:
    score = 0.0
    if company_name:
        score += 0.3
    if about_text:
        score += 0.4
    if industry:
        score += 0.3
    return round(min(score, 1.0), 2)


def explain_confidence(
    company_name: Optional[str],
    about_text: Optional[str],
    industry: Optional[str],
) -> str:
    reasons = []
    if company_name:
        reasons.append("company_name")
    if about_text:
        reasons.append("description")
    if industry:
        reasons.append("industry_heuristic")
    return ",".join(reasons) if reasons else "low_signal"


# -------------------------------------------------------------------
# UTILITIES
# -------------------------------------------------------------------


def normalize_url(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        return "https://" + url
    return url


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _empty_result(url: str, error: str) -> Dict:
    return {
        "company_name": None,
        "website": url,
        "about_text": None,
        "industry": None,
        "address": None,
        "phone": None,
        "contact": None,
        "linkedin_url": None,
        "bbb_rating": None,
        "scrape_confidence": 0.0,
        "_scrape_meta": {"error": error},
    }
