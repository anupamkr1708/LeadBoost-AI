import os
import time
from typing import Dict, Optional

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate


# -------------------------------------------------------------------
# PUBLIC API
# -------------------------------------------------------------------


def generate_message(lead_data: Dict, style: str = "professional") -> Dict:
    """
    Generate a personalized outreach message.

    Adds:
    - outreach_message
    - message_style
    - message_metadata
    """

    lead = lead_data.copy()

    sender_org = os.getenv("SENDER_ORG", "Our Company")
    model_name = os.getenv("LLM_MODEL", "gemma2-9b-it")

    prompt = build_prompt(lead, sender_org, style)

    message, metadata = run_llm(prompt, model_name)

    if not message:
        lead["outreach_message"] = fallback_message(lead, sender_org)
        lead["message_style"] = "fallback"
        lead["message_metadata"] = {"source": "fallback"}
        return lead

    lead["outreach_message"] = message
    lead["message_style"] = style
    lead["message_metadata"] = metadata

    return lead


# -------------------------------------------------------------------
# PROMPT ENGINEERING
# -------------------------------------------------------------------


def build_prompt(lead: Dict, sender_org: str, style: str) -> ChatPromptTemplate:
    """
    Builds a controlled prompt with explicit tone instructions.
    """

    style_instructions = {
        "professional": "Write a concise, professional B2B outreach email.",
        "friendly": "Write a friendly and conversational outreach message.",
        "short": "Write a very short, high-impact outreach message.",
    }

    instruction = style_instructions.get(style, style_instructions["professional"])

    return ChatPromptTemplate.from_messages(
        [
            (
                "system",
                f"You are a sales assistant. {instruction} "
                "Do not exaggerate or fabricate facts.",
            ),
            (
                "human",
                f"""
Sender Organization: {sender_org}
Recipient Company: {lead.get('company_name')}
Industry: {lead.get('industry')}
Website: {lead.get('website')}
Description: {lead.get('about_text')}

Write a personalized outreach message introducing {sender_org}
and explaining briefly why a conversation could be valuable.
         """,
            ),
        ]
    )


# -------------------------------------------------------------------
# LLM EXECUTION
# -------------------------------------------------------------------


def run_llm(prompt: ChatPromptTemplate, model_name: str) -> (Optional[str], Dict):
    """
    Executes the LLM safely and returns message + metadata.
    """

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None, {}

    llm = ChatGroq(api_key=api_key, model=model_name, temperature=0.4, max_tokens=200)

    start_time = time.time()

    try:
        chain = prompt | llm
        response = chain.invoke({})

        content = response.content if hasattr(response, "content") else str(response)

        metadata = {
            "model": model_name,
            "temperature": 0.4,
            "latency_ms": int((time.time() - start_time) * 1000),
            "source": "llm",
        }

        return content.strip(), metadata

    except Exception:
        return None, {}


# -------------------------------------------------------------------
# FALLBACK MESSAGE
# -------------------------------------------------------------------


def fallback_message(lead: Dict, sender_org: str) -> str:
    """
    Deterministic fallback message when LLM is unavailable.
    """

    company = lead.get("company_name", "your company")
    industry = lead.get("industry", "your industry")

    return (
        f"Hi {company} team,\n\n"
        f"I came across your work in the {industry} space and thought "
        f"there could be value in a quick conversation.\n\n"
        f"We at {sender_org} work with companies like yours to explore "
        f"growth and efficiency opportunities.\n\n"
        f"Best regards,\n"
        f"{sender_org}"
    )
