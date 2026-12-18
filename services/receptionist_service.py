"""Gemini-powered receptionist intent detection and request routing."""
import json
import os
import re
from google import genai
from google.genai import types

ALLOWED_DEPARTMENTS = {
    "Sales", "Customer Support", "Technical Support", "Billing", "General Enquiry", "Human Agent"
}


def _extract_json(text: str) -> dict:
    """Parse JSON even if the model surrounds it with markdown fences."""
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise ValueError("The AI receptionist returned an invalid response format.")
        return json.loads(match.group(0))


def handle_receptionist_query(
    question: str,
    history: list,
    company_name: str,
    business_description: str,
    support_hours: str,
    support_email: str,
) -> dict:
    """Return a customer-facing response and routing metadata."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured in your .env file.")

    client = genai.Client(api_key=api_key)
    history_text = "\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in history[-8:]
    )

    prompt = f"""
You are the virtual receptionist for {company_name}. Be welcoming, professional,
brief, and natural. Your job is to greet visitors, understand their intent, answer
only from the verified business information below, and route requests to the right
team. Do not claim that a call, appointment, ticket, transfer, or booking has actually
been completed. This demo can only recommend a department; it cannot transfer calls.
Do not invent phone numbers, prices, policies, availability, or guarantees.
If details are missing, ask one useful follow-up question or direct the visitor to
{support_email}. Keep the spoken reply to 1-4 short sentences.

VERIFIED BUSINESS INFORMATION
Company: {company_name}
Description: {business_description}
Support hours: {support_hours}
Support email: {support_email}

ROUTING RULES
- New purchase, quote, product/service interest, partnership -> Sales
- Existing service issue, complaint, order or general help -> Customer Support
- Login, software bug, integration or technical problem -> Technical Support
- Invoice, payment, refund or subscription payment -> Billing
- General company information -> General Enquiry
- Urgent, sensitive, angry, or explicitly human-requested -> Human Agent

RECENT CONVERSATION
{history_text or '(No previous messages)'}

LATEST VISITOR MESSAGE
{question}

Return ONLY valid JSON with this exact schema:
{{
  "reply": "customer-facing response",
  "intent": "short intent label",
  "department": "one allowed department",
  "priority": "Low, Normal, or High",
  "needs_human": false,
  "follow_up_question": "one question or empty string"
}}
"""

    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.25,
            max_output_tokens=450,
            response_mime_type="application/json",
        ),
    )
    data = _extract_json(response.text or "")

    reply = str(data.get("reply", "")).strip()
    if not reply:
        raise ValueError("The AI receptionist did not return a reply.")

    department = str(data.get("department", "General Enquiry")).strip()
    if department not in ALLOWED_DEPARTMENTS:
        department = "General Enquiry"

    priority = str(data.get("priority", "Normal")).title()
    if priority not in {"Low", "Normal", "High"}:
        priority = "Normal"

    return {
        "reply": reply,
        "intent": str(data.get("intent", "General enquiry")).strip(),
        "department": department,
        "priority": priority,
        "needs_human": bool(data.get("needs_human", department == "Human Agent")),
        "follow_up_question": str(data.get("follow_up_question", "")).strip(),
    }
