"""Local Ollama LLM service for Hinglish Kundli and Palmistry readings."""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from typing import Any

import requests


OLLAMA_GENERATE_URL = os.getenv("OLLAMA_GENERATE_URL", "http://localhost:11434/api/generate")
OLLAMA_BASE_URL = OLLAMA_GENERATE_URL.rsplit("/api/", 1)[0]
KUNDLI_MODEL = os.getenv("OLLAMA_KUNDLI_MODEL", "llama3.1")
PALM_MODEL = os.getenv("OLLAMA_PALM_MODEL", "llama3.2-vision")
OLLAMA_CONNECT_TIMEOUT = int(os.getenv("OLLAMA_CONNECT_TIMEOUT", "10"))
OLLAMA_TIMEOUT_SECONDS = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))
OLLAMA_KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "30m")


class OllamaServiceError(RuntimeError):
    """Raised when the local Ollama server cannot be reached or returns an error."""


def _call_ollama(payload: dict[str, Any]) -> str:
    try:
        response = requests.post(
            OLLAMA_GENERATE_URL,
            json=payload,
            timeout=(OLLAMA_CONNECT_TIMEOUT, OLLAMA_TIMEOUT_SECONDS),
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


def _stream_ollama(payload: dict[str, Any]) -> Iterator[str]:
    """Stream text chunks from local Ollama so browsers never hit proxy timeouts."""
    stream_payload = {**payload, "stream": True}
    try:
        with requests.post(
            OLLAMA_GENERATE_URL,
            json=stream_payload,
            stream=True,
            timeout=(OLLAMA_CONNECT_TIMEOUT, OLLAMA_TIMEOUT_SECONDS),
        ) as response:
            if response.status_code != 200:
                raise OllamaServiceError(
                    f"Ollama returned HTTP {response.status_code}: {response.text[:400]}"
                )
            for raw_line in response.iter_lines(decode_unicode=True):
                if not raw_line:
                    continue
                try:
                    chunk = json.loads(raw_line)
                except ValueError:
                    continue
                if chunk.get("error"):
                    raise OllamaServiceError(f"Ollama error: {chunk['error']}")
                token = chunk.get("response")
                if token:
                    yield token
                if chunk.get("done"):
                    break
    except requests.RequestException as exc:
        raise OllamaServiceError(
            f"Lost connection to local Ollama at {OLLAMA_GENERATE_URL}. "
            f"Details: {exc}"
        ) from exc


def _compact_kundli_summary(kundli_data: dict[str, Any]) -> str:
    """Build a compact, token-efficient summary so Ollama responds quickly."""
    summary = kundli_data.get("summary", {})
    birth = kundli_data.get("birth_details", {})
    loc = kundli_data.get("location", {})
    asc = kundli_data.get("ascendant", {})
    planets = kundli_data.get("planets", {})

    lines = [
        f"Name: {kundli_data.get('name') or 'Dost'}",
        f"Birth: {birth.get('dob', '')} {str(birth.get('time', ''))[:5]} ({loc.get('city', '')}, {loc.get('country', '')})",
        f"Lagna: {summary.get('lagna', '')} {asc.get('degree_dms', '')}, {asc.get('nakshatra', '')} Pada {asc.get('pada', '')}",
        f"Chandra Rashi: {summary.get('chandra_rashi', '')} | Janma Nakshatra: {summary.get('janma_nakshatra', '')}",
        f"Surya Rashi: {summary.get('surya_rashi', '')}",
        "Planets:",
    ]
    for planet_name, pdata in planets.items():
        retro = " [Retrograde]" if pdata.get("retrograde") else ""
        lines.append(
            f"- {planet_name} ({pdata.get('vedic_name', '')}): "
            f"{pdata.get('rashi', '')} ({pdata.get('rashi_vedic', '')}), "
            f"House {pdata.get('house', '')}, {pdata.get('degree_dms', '')}, "
            f"{pdata.get('nakshatra', '')} P{pdata.get('pada', '')}{retro}"
        )
    return "\n".join(lines)


def _build_kundli_prompt(kundli_data: dict[str, Any]) -> str:
    person_name = kundli_data.get("name") or "Dost"
    compact_chart = _compact_kundli_summary(kundli_data)

    return f"""Tum ek friendly, warm aur positive Vedic Astrologer ho.
Neeche diye gaye Lahiri Ayanamsa Kundli chart ke basis par {person_name} ke liye ek crisp, insightful aur encouraging reading likho **natural Hinglish** mein (Hindi in Roman script).

Cover these 5 short sections:
1. Namaste & Core Vibe (Lagna, Chandra Rashi aur Nakshatra summary)
2. Personality & Strengths
3. Career & Growth
4. Wealth & Financial Mindset
5. Practical Positive Tip

Rules:
- Language sirf natural Hinglish rakho, easy aur warm tone mein.
- Asli Rashi, House aur Nakshatra names accurately use karo.
- Koi fear-mongering ya negative guarantee mat do; end mein 1-line guidance disclaimer daalo.
- Concise rakho (approx 220-300 words).

Kundli Summary:
{compact_chart}
"""


def _build_palm_prompt() -> str:
    return """Tum ek expert, friendly aur positive Palmistry (Hastrekha Shastra) reader ho.
Yeh ek contrast-enhanced grayscale palm photo hai jismein lines ko clearly highlight kiya gaya hai.
Is photo ko dhyaan se dekh kar ek encouraging, grounded reading likho **natural Hinglish** mein (Hindi written in Roman script).

Cover these sections clearly:
1. Heart Line (Hriday Rekha) — emotional nature aur relationships
2. Head Line (Mastishk Rekha) — thinking style, focus aur decision-making
3. Life Line (Jeevan Rekha) — energy, vitality aur adaptability (darr bilkul mat failao)
4. Fate Line / Other Notable Lines (sirf agar photo mein clearly dikhein; warna honestly mention karo)
5. Overall Strengths & Practical Guidance

Rules:
- Natural, warm Hinglish tone use karo.
- Sirf visible features describe karo; agar image blur/unclear ho toh better photo tip do.
- Koi medical diagnosis ya negative death/illness prediction mat do.
- End mein 1-line disclaimer daalo ki yeh entertainment aur self-reflection guidance ke liye hai.
"""


def check_ollama_health() -> dict[str, Any]:
    """Quickly inspect local Ollama availability and loaded models."""
    try:
        tags_resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        ps_resp = requests.get(f"{OLLAMA_BASE_URL}/api/ps", timeout=3)
        tags = tags_resp.json().get("models", []) if tags_resp.status_code == 200 else []
        loaded = ps_resp.json().get("models", []) if ps_resp.status_code == 200 else []
        return {
            "reachable": tags_resp.status_code == 200,
            "installed_models": [m.get("name") for m in tags if isinstance(m, dict)],
            "loaded_models": [m.get("name") for m in loaded if isinstance(m, dict)],
        }
    except requests.RequestException:
        return {"reachable": False, "installed_models": [], "loaded_models": []}


def generate_kundli_reading(kundli_data: dict[str, Any], model: str = KUNDLI_MODEL) -> str:
    """Generate a friendly, insightful Vedic Kundli reading in natural Hinglish using local Ollama."""
    payload = {
        "model": model,
        "prompt": _build_kundli_prompt(kundli_data),
        "stream": False,
        "keep_alive": OLLAMA_KEEP_ALIVE,
        "options": {"temperature": 0.7, "num_predict": 480},
    }
    return _call_ollama(payload)


def stream_kundli_reading(kundli_data: dict[str, Any], model: str = KUNDLI_MODEL) -> Iterator[str]:
    """Yield Hinglish Kundli reading tokens live from local Ollama."""
    payload = {
        "model": model,
        "prompt": _build_kundli_prompt(kundli_data),
        "keep_alive": OLLAMA_KEEP_ALIVE,
        "options": {"temperature": 0.7, "num_predict": 480},
    }
    return _stream_ollama(payload)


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
        "keep_alive": OLLAMA_KEEP_ALIVE,
        "options": {"temperature": 0.6, "num_predict": 520},
    }
    return _call_ollama(payload)


def generate_palm_reading_with_meta(
    image_base64: str, model: str = PALM_MODEL, mime_type: str = "image/jpeg"
) -> tuple[str, str]:
    """Analyze a palm image and return (reading, provider_used)."""
    return generate_palm_reading(image_base64, model=model, mime_type=mime_type), f"ollama:{model}"
