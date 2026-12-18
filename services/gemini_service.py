import os
from google import genai
from google.genai import types


def generate_support_reply(question: str, history: list, business_context: str) -> str:
    """Generate a concise customer-support answer using Gemini."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    client = genai.Client(api_key=api_key)

    conversation = []
    for message in history[-10:]:
        role = "user" if message["role"] == "user" else "model"
        conversation.append(
            types.Content(
                role=role,
                parts=[types.Part(text=message["content"])],
            )
        )
    conversation.append(
        types.Content(role="user", parts=[types.Part(text=question)])
    )

    system_instruction = f"""
You are a friendly, professional customer support assistant for the company below.
Answer in clear, natural language suitable for being read aloud.
Keep most replies between 2 and 5 sentences. Be empathetic and action-oriented.
Never claim an action was completed unless the user or an available tool confirms it.
Never invent policies, prices, delivery timelines, contact numbers, or service guarantees.
If information is missing, be transparent and direct the customer to the listed support email.

BUSINESS CONTEXT:
{business_context}
"""
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=conversation,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.4,
            max_output_tokens=350,
        ),
    )
    answer = (response.text or "").strip()
    if not answer:
        raise RuntimeError("Gemini returned an empty response.")
    return answer
