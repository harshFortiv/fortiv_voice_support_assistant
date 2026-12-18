import os
from fishaudio import FishAudio


def text_to_speech(text: str) -> bytes:
    """Convert assistant text to MP3 audio with Fish Audio."""
    api_key = os.getenv("FISH_API_KEY")
    if not api_key:
        raise RuntimeError("FISH_API_KEY is not configured.")

    client = FishAudio()  # Reads FISH_API_KEY from the environment
    model = os.getenv("FISH_MODEL", "s3-pro-free")
    audio = client.tts.convert(text=text, model=model)
    return bytes(audio)
