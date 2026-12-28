"""Local Ollama LLM service for Hinglish Kundli and Palmistry readings."""

from __future__ import annotations

import json
import os
from typing import Any

import requests


OLLAMA_GENERATE_URL = os.getenv("OLLAMA_GENERATE_URL", "http://localhost:11434/api/generate")
KUNDLI_MODEL = os.getenv("OLLAMA_KUNDLI_MODEL", "llama3.1")
PALM_MODEL = os.getenv("OLLAMA_PALM_MODEL", "llama3.2-vision")
OLLAMA_TIMEOUT_SECONDS = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "180"))


class OllamaServiceError(RuntimeError):
    """Raised when the local Ollama server cannot be reached or returns an error."""


def _call_ollama(payload: dict[str, Any]) -> str:
    try:
        response = requests.post(
            OLLAMA_GENERATE_URL,
            json=payload,
            timeout=OLLAMA_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise OllamaServiceError(
            f"Could not connect to local Ollama at {OLLAMA_GENERATE_URL}. "
            "Make sure Ollama is running and the required model is pulled. "
            f"Details: {exc}"
        ) from exc

    if response.status_code != 200:
        raise OllamaServiceError(
            f"Ollama returned HTTP {response.status_code}: {response.text[:400]}"
        )

    try:
        data = response.json()
    except ValueError as exc:
        raise OllamaServiceError("Ollama returned a non-JSON response.") from exc

    text = data.get("response", "").strip()
    if not text:
        raise OllamaServiceError("Ollama returned an empty response.")
    return text


def _build_kundli_prompt(kundli_data: dict[str, Any]) -> str:
    person_name = kundli_data.get("name") or "Dost"
    compact_json = json.dumps(kundli_data, indent=2, ensure_ascii=False)

    return f"""Tum ek friendly, knowledgeable aur positive Vedic Astrologer (Jyotish Acharya) ho.
Neeche diye gaye Lahiri Ayanamsa Vedic Kundli JSON data ko analyze karke {person_name} ke liye ek warm, practical aur insightful reading likho **natural Hinglish** mein (Hindi in English/Roman script, jaise India mein log WhatsApp/Instagram par baat karte hain).

Zaroori sections cover karo:
1. **Namaste & Core Vibe** (Lagna, Chandra Rashi aur Janma Nakshatra ka quick summary)
2. **Personality & Strengths** (Ascendant, Moon, Sun aur prominent planets ke basis par)
3. **Career & Growth** (suitable fields, work style, Mars/Mercury/Jupiter/Saturn placement ka impact)
4. **Wealth & Financial Mindset** (money habits, growth opportunities aur practical tip)
5. **Quick Positive Remedy / Practical Advice** (simple, grounded aur encouraging tips)

Rules:
- Language sirf natural Hinglish rakho (easy to read, friendly tone).
- Fear-mongering ya negative guarantees bilkul mat do.
- Data mein diye gaye asli Rashi, House, aur Nakshatra names accurate tarike se reference karo.
- End mein ek chota disclaimer daalo ki yeh astrological guidance ke liye hai, deterministic prediction nahi.

Vedic Kundli Data:
{compact_json}
"""


def _build_palm_prompt() -> str:
    return """Tum ek expert, friendly aur positive Palmistry (Hastrekha Shastra) reader ho.
Yeh ek contrast-enhanced grayscale palm photo hai jismein lines ko clearly highlight kiya gaya hai.
Is photo ko dhyaan se dekh kar ek encouraging, detailed aur grounded reading likho **natural Hinglish** mein (Hindi written in Roman script).

Zaroori sections cover karo:
1. **Heart Line (Hriday Rekha)** — emotional nature, relationships aur care style
2. **Head Line (Mastishk Rekha)** — thinking style, focus, creativity aur decision-making
3. **Life Line (Jeevan Rekha)** — energy, vitality, adaptability aur life flow (darr bilkul mat failao)
4. **Fate Line / Other Notable Lines** (sirf agar photo mein clearly dikhein; agar blur/unclear ho toh honestly mention karo)
5. **Overall Strengths & Practical Guidance**

Rules:
- Natural, warm Hinglish tone use karo.
- Sirf wohi cheezein describe karo jo image mein actually visible lagein; agar image unclear ho ya palm proper angle mein na ho toh politely better photo lene ki tip do.
- Koi medical diagnosis ya negative death/illness prediction mat do.
- End mein ek short disclaimer daalo ki yeh entertainment aur self-reflection guidance ke liye hai.
"""


def generate_kundli_reading(kundli_data: dict[str, Any], model: str = KUNDLI_MODEL) -> str:
    """Generate a friendly, insightful Vedic Kundli reading in natural Hinglish using local Ollama."""
    payload = {
        "model": model,
        "prompt": _build_kundli_prompt(kundli_data),
        "stream": False,
        "options": {"temperature": 0.7},
    }
    return _call_ollama(payload)


def generate_kundli_reading_with_meta(
    kundli_data: dict[str, Any], model: str = KUNDLI_MODEL
) -> tuple[str, str]:
    """Generate a Vedic Kundli reading and return (reading, provider_used)."""
    return generate_kundli_reading(kundli_data, model=model), f"ollama:{model}"


def generate_palm_reading(
    image_base64: str, model: str = PALM_MODEL, mime_type: str = "image/jpeg"
) -> str:
    """Analyze a preprocessed base64 palm image using local Ollama vision model."""
    del mime_type  # Ollama accepts raw base64 images directly.
    if not image_base64:
        raise ValueError("image_base64 must not be empty.")
    payload = {
        "model": model,
        "prompt": _build_palm_prompt(),
        "images": [image_base64],
        "stream": False,
        "options": {"temperature": 0.6},
    }
    return _call_ollama(payload)


def generate_palm_reading_with_meta(
    image_base64: str, model: str = PALM_MODEL, mime_type: str = "image/jpeg"
) -> tuple[str, str]:
    """Analyze a palm image and return (reading, provider_used)."""
    return generate_palm_reading(image_base64, model=model, mime_type=mime_type), f"ollama:{model}"
