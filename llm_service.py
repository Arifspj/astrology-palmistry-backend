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


_OWN_SIGNS: dict[str, set[str]] = {
    "Sun": {"Leo"},
    "Moon": {"Cancer"},
    "Mars": {"Aries", "Scorpio"},
    "Mercury": {"Gemini", "Virgo"},
    "Jupiter": {"Sagittarius", "Pisces"},
    "Venus": {"Taurus", "Libra"},
    "Saturn": {"Capricorn", "Aquarius"},
}

_EXALTED_SIGNS: dict[str, str] = {
    "Sun": "Aries",
    "Moon": "Taurus",
    "Mars": "Capricorn",
    "Mercury": "Virgo",
    "Jupiter": "Cancer",
    "Venus": "Pisces",
    "Saturn": "Libra",
}


def _detect_key_yogas(kundli_data: dict[str, Any]) -> list[str]:
    """Detect common classical Vedic yogas and chart highlights deterministically."""
    planets = kundli_data.get("planets", {})
    if not planets:
        return []

    highlights: list[str] = []
    house_map: dict[int, list[str]] = {}
    for pname, pdata in planets.items():
        h = pdata.get("house")
        if isinstance(h, int):
            house_map.setdefault(h, []).append(pname)
        rashi = pdata.get("rashi", "")
        if rashi and rashi == _EXALTED_SIGNS.get(pname):
            highlights.append(f"{pname} exalted in {rashi} (House {h})")
        elif rashi and rashi in _OWN_SIGNS.get(pname, set()):
            highlights.append(f"{pname} in own sign {rashi} (House {h})")

    # Gajakesari Yoga: Jupiter in Kendra (1, 4, 7, 10) from Moon
    moon = planets.get("Moon")
    jupiter = planets.get("Jupiter")
    if moon and jupiter and moon.get("house") and jupiter.get("house"):
        dist = ((jupiter["house"] - moon["house"]) % 12) + 1
        if dist in {1, 4, 7, 10}:
            highlights.append(
                f"Gajakesari Yoga (Moon & Jupiter in Kendra, {dist} house apart) — wisdom, respect & strong intuition"
            )

    # Chandra-Mangal Yoga: Moon and Mars conjunct or in 7th from each other
    mars = planets.get("Mars")
    if moon and mars and moon.get("house") and mars.get("house"):
        dist = ((mars["house"] - moon["house"]) % 12) + 1
        if dist in {1, 7}:
            highlights.append("Chandra-Mangal Yoga — drive, emotional courage & earning ability")

    # Budhaditya Yoga: Sun and Mercury in same house
    sun = planets.get("Sun")
    mercury = planets.get("Mercury")
    if sun and mercury and sun.get("house") == mercury.get("house"):
        highlights.append(f"Budhaditya Yoga (House {sun['house']}) — sharp intellect & communication")

    # Lakshmi-Narayan Yoga: Mercury and Venus in same house
    venus = planets.get("Venus")
    if mercury and venus and mercury.get("house") == venus.get("house"):
        highlights.append(
            f"Lakshmi-Narayan Yoga (House {mercury['house']}) — creativity, charm & financial sense"
        )

    # Stellium (3+ planets in one house)
    for house_num, occupants in sorted(house_map.items()):
        if len(occupants) >= 3:
            highlights.append(
                f"Strong Stellium in House {house_num}: {', '.join(occupants)} — major life focus in this house"
            )

    return highlights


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

    yogas = _detect_key_yogas(kundli_data)
    if yogas:
        lines.append("Key Yogas & Highlights:")
        for y in yogas:
            lines.append(f"- {y}")

    return "\n".join(lines)


def _build_kundli_prompt(kundli_data: dict[str, Any]) -> str:
    person_name = kundli_data.get("name") or "Dost"
    compact_chart = _compact_kundli_summary(kundli_data)

    return f"""Tum ek modern, warm aur practical Vedic Astrologer ho jo young Indians se bilkul natural Hinglish mein baat karta hai (like a smart friend explaining their birth chart over chai).

Style example (follow this natural tone, do NOT copy literally):
"Aapka Gemini Lagna aapko naturally curious aur quick-thinking banata hai. Baatein samajhna aur logon se connect karna aapki real superpower hai."

Ab neeche diye gaye Lahiri Ayanamsa chart ke basis par {person_name} ke liye ek fresh, accurate aur personalized Hinglish reading likho.

Cover these 5 sections:
**1. Core Vibe** (2-3 lines: Lagna, Moon sign aur Nakshatra ka natural blend)
**2. Personality & Strengths** (specific planets aur detected yogas ke basis par)
**3. Career & Growth** (3-4 concrete modern career fields jaise media, tech, design, education, strategy, etc. jo chart se match karein)
**4. Money & Wealth Mindset** (practical strengths + ek smart financial habit)
**5. Simple Practical Tip** (2 short actionable habits — koi darr ya superstition nahi)

Strict Rules:
- Har sentence mein NAYE words aur ideas use karo. "samman aur aatmavishvas" ya "kushalta" jaise words ko baar-baar repeat BILKUL mat karo.
- Stiff Sanskrit/textbook Hindi mat likho — simple everyday Hinglish (mixed with natural English words like career, focus, creative, confidence, mindset).
- Neeche diye gaye asli Yogas, Houses, Rashis aur Nakshatra names accurately mention karo.
- End mein 1 short disclaimer line daalo ki yeh self-reflection guidance hai.
- Length: crisp 260-340 words.

Chart Data:
{compact_chart}
"""


def _build_palm_prompt() -> str:
    return """Tum ek expert, friendly aur modern Palmistry (Hastrekha Shastra) reader ho jo bilkul natural, conversational Hinglish mein baat karta hai (simple everyday Hindi + English words).

Yeh ek contrast-enhanced grayscale palm photo hai jismein lines ko clearly highlight kiya gaya hai.
Is photo ko dhyaan se dekh kar ek encouraging, specific aur grounded reading likho.

Cover these sections:
**1. Heart Line (Hriday Rekha)** — emotional vibe, relationships aur care style
**2. Head Line (Mastishk Rekha)** — thinking style, focus aur decision-making
**3. Life Line (Jeevan Rekha)** — energy, adaptability aur lifestyle flow (darr bilkul mat failao)
**4. Fate Line / Extra Lines** — sirf agar photo mein clearly dikhein; agar blur/unclear ho toh honestly batao
**5. Strengths & Practical Tip**

Strict Rules:
- Same words baar-baar repeat mat karo; fresh, natural Hinglish likho.
- Sirf wohi describe karo jo image mein actually visible lage; blur ho toh politely better photo tip do.
- Koi medical diagnosis ya negative death/illness prediction mat do.
- End mein 1-line disclaimer daalo ki yeh entertainment aur self-reflection ke liye hai.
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
        "options": {
            "temperature": 0.78,
            "top_p": 0.9,
            "repeat_penalty": 1.22,
            "num_predict": 520,
        },
    }
    return _call_ollama(payload)


def stream_kundli_reading(kundli_data: dict[str, Any], model: str = KUNDLI_MODEL) -> Iterator[str]:
    """Yield Hinglish Kundli reading tokens live from local Ollama."""
    payload = {
        "model": model,
        "prompt": _build_kundli_prompt(kundli_data),
        "keep_alive": OLLAMA_KEEP_ALIVE,
        "options": {
            "temperature": 0.78,
            "top_p": 0.9,
            "repeat_penalty": 1.22,
            "num_predict": 520,
        },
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
        "options": {
            "temperature": 0.68,
            "top_p": 0.9,
            "repeat_penalty": 1.2,
            "num_predict": 520,
        },
    }
    return _call_ollama(payload)


def generate_palm_reading_with_meta(
    image_base64: str, model: str = PALM_MODEL, mime_type: str = "image/jpeg"
) -> tuple[str, str]:
    """Analyze a palm image and return (reading, provider_used)."""
    return generate_palm_reading(image_base64, model=model, mime_type=mime_type), f"ollama:{model}"
