import re


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def make_transcript(messages: list) -> str:
    lines = []
    for item in messages:
        speaker = "Customer" if item["role"] == "user" else "Assistant"
        lines.append(f"{speaker}: {item['content']}")
    return "\n\n".join(lines)
