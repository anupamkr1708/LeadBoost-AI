from typing import Dict


# -------------------------------------------------------------------
# SCORING CONFIGURATION
# -------------------------------------------------------------------

SCORING_CONFIG = {
    "industry_match": {
        "preferred_industries": ["Software", "SaaS", "Consulting"],
        "weight": 25,
    },
    "company_size": {"preferred_employee_ranges": ["11-50", "51-200"], "weight": 20},
    "email_quality": {"min_confidence": 0.6, "weight": 15},
    "scrape_quality": {"min_confidence": 0.6, "weight": 15},
    "enrichment_quality": {"min_confidence": 0.6, "weight": 15},
    "linkedin_presence": {"weight": 10},
}


MAX_SCORE = sum(rule["weight"] for rule in SCORING_CONFIG.values())


# -------------------------------------------------------------------
# PUBLIC API
# -------------------------------------------------------------------


def score_lead(lead_data: Dict) -> Dict:
    """
    Score a lead based on configurable business signals.

    Adds:
    - score (0–100)
    - score_breakdown
    - qualification_label
    """

    lead = lead_data.copy()
    breakdown = {}
    score = 0

    # Industry Match
    industry = lead.get("industry")
    rule = SCORING_CONFIG["industry_match"]
    matched = industry in rule["preferred_industries"]
    breakdown["industry_match"] = matched
    if matched:
        score += rule["weight"]

    # Company Size
    employees = lead.get("employees")
    rule = SCORING_CONFIG["company_size"]
    matched = employees in rule["preferred_employee_ranges"]
    breakdown["company_size"] = matched
    if matched:
        score += rule["weight"]

    # Email Quality
    email_conf = lead.get("email_confidence", 0)
    rule = SCORING_CONFIG["email_quality"]
    passed = email_conf >= rule["min_confidence"]
    breakdown["email_quality"] = {"confidence": round(email_conf, 2), "passed": passed}
    if passed:
        score += rule["weight"]

    # Scrape Quality
    scrape_conf = lead.get("scrape_confidence", 0)
    rule = SCORING_CONFIG["scrape_quality"]
    passed = scrape_conf >= rule["min_confidence"]
    breakdown["scrape_quality"] = {
        "confidence": round(scrape_conf, 2),
        "passed": passed,
    }
    if passed:
        score += rule["weight"]

    # Enrichment Quality
    enrich_conf = lead.get("enrichment_confidence", 0)
    rule = SCORING_CONFIG["enrichment_quality"]
    passed = enrich_conf >= rule["min_confidence"]
    breakdown["enrichment_quality"] = {
        "confidence": round(enrich_conf, 2),
        "passed": passed,
    }
    if passed:
        score += rule["weight"]

    # LinkedIn Presence
    rule = SCORING_CONFIG["linkedin_presence"]
    has_linkedin = bool(lead.get("linkedin_url"))
    breakdown["linkedin_presence"] = has_linkedin
    if has_linkedin:
        score += rule["weight"]

    normalized_score = round((score / MAX_SCORE) * 100, 2)

    lead["score"] = normalized_score
    lead["score_breakdown"] = breakdown
    lead["qualification_label"] = classify_lead(normalized_score)

    return lead


# -------------------------------------------------------------------
# UTILITIES
# -------------------------------------------------------------------


def classify_lead(score: float) -> str:
    """
    Human-readable qualification bucket.
    """
    if score >= 80:
        return "High Priority"
    if score >= 60:
        return "Qualified"
    if score >= 40:
        return "Needs Review"
    return "Low Priority"
