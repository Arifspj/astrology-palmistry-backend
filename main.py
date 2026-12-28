"""FastAPI backend server for AI Vedic Astrology (Kundli) and Palmistry readings."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from astrology_engine import calculate_kundli
from llm_service import (
    KUNDLI_MODEL,
    OLLAMA_GENERATE_URL,
    PALM_MODEL,
    OllamaServiceError,
    generate_kundli_reading_with_meta,
    generate_palm_reading_with_meta,
)
from palmistry_engine import preprocess_palm_image_to_base64


STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="AI Astrology (Kundli) & Palmistry Backend",
    description=(
        "FastAPI service combining Swiss Ephemeris Lahiri Ayanamsa Vedic calculations, "
        "OpenCV palm line enhancement, and 100% local Ollama Hinglish AI readings."
    ),
    version="1.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class KundliRequest(BaseModel):
    name: str = Field(..., examples=["Aarav Sharma"])
    dob: str = Field(..., description="YYYY-MM-DD or DD Month YYYY", examples=["1998-08-15"])
    time: str = Field(..., description="24-hour HH:MM or HH:MM:SS", examples=["14:30"])
    city: str = Field(..., examples=["Patna"])
    country: str = Field(..., examples=["India"])
    include_ai_reading: bool = Field(
        default=True,
        description="Set false to fetch only the Vedic planetary calculations.",
    )
    latitude: Optional[float] = Field(
        default=None,
        description="Optional override latitude (skips Nominatim lookup when provided with longitude).",
    )
    longitude: Optional[float] = Field(
        default=None,
        description="Optional override longitude (skips Nominatim lookup when provided with latitude).",
    )
    timezone: Optional[str] = Field(
        default=None,
        description="Optional IANA timezone override (e.g., Asia/Kolkata).",
    )


@app.get("/", include_in_schema=False)
def serve_ui():
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return api_info()


@app.get("/api/info")
def api_info() -> dict[str, object]:
    return {
        "service": "AI Astrology (Kundli) & Palmistry Backend",
        "status": "ok",
        "llm_provider": "ollama",
        "ollama_url": OLLAMA_GENERATE_URL,
        "models": {
            "kundli": KUNDLI_MODEL,
            "palmistry": PALM_MODEL,
        },
        "endpoints": ["GET /", "POST /api/kundli", "POST /api/palm-reading", "GET /health"],
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.post("/api/kundli")
def kundli_endpoint(request: KundliRequest) -> dict[str, object]:
    """Calculate Vedic Kundli planetary positions and generate a Hinglish AI reading."""
    try:
        planetary_data = calculate_kundli(
            dob=request.dob,
            birth_time=request.time,
            city=request.city,
            country=request.country,
            name=request.name,
            latitude=request.latitude,
            longitude=request.longitude,
            tz_name=request.timezone,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    ai_reading: Optional[str] = None
    ai_status = "skipped"
    ai_provider: Optional[str] = None
    ai_error: Optional[str] = None

    if request.include_ai_reading:
        try:
            ai_reading, ai_provider = generate_kundli_reading_with_meta(planetary_data)
            ai_status = "ok"
        except OllamaServiceError as exc:
            ai_status = "llm_unavailable"
            ai_error = str(exc)

    return {
        "name": request.name,
        "planetary_data": planetary_data,
        "ai_status": ai_status,
        "ai_provider": ai_provider,
        "prediction": ai_reading,
        "ai_error": ai_error,
    }


@app.post("/api/palm-reading")
async def palm_reading_endpoint(
    file: UploadFile = File(...),
    include_preview: bool = Query(
        default=False,
        description="Set true to return the CLAHE-enhanced grayscale palm preview as a data URL.",
    ),
) -> dict[str, object]:
    """Preprocess an uploaded palm photo and return a Hinglish AI palmistry reading."""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a valid image file (JPEG, PNG, or WebP).",
        )

    image_bytes = await file.read()
    try:
        processed = preprocess_palm_image_to_base64(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    preview_url = (
        f"data:{processed['mime_type']};base64,{processed['image_base64']}"
        if include_preview
        else None
    )

    try:
        reading, provider_used = generate_palm_reading_with_meta(
            processed["image_base64"], mime_type=processed["mime_type"]
        )
    except OllamaServiceError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "message": str(exc),
                "preprocessing": processed["metadata"],
                "enhanced_preview": preview_url,
            },
        ) from exc

    return {
        "filename": file.filename,
        "provider": provider_used,
        "preprocessing": processed["metadata"],
        "enhanced_preview": preview_url,
        "reading": reading,
    }

