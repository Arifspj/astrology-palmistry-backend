"""FastAPI backend server for AI Vedic Astrology (Kundli) and Palmistry readings."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from astrology_engine import calculate_kundli
from llm_service import (
    KUNDLI_MODEL,
    OLLAMA_GENERATE_URL,
    PALM_MODEL,
    OllamaServiceError,
    check_ollama_health,
    generate_kundli_reading_with_meta,
    generate_palm_reading_with_meta,
    stream_kundli_reading,
)
from palmistry_engine import preprocess_palm_image_to_base64
from pdf_generator import build_kundli_pdf


STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="AI Astrology (Kundli) & Palmistry Backend",
    description=(
        "FastAPI service combining Swiss Ephemeris Lahiri Ayanamsa Vedic calculations, "
        "OpenCV palm line enhancement, and 100% local Ollama Hinglish AI readings."
    ),
    version="1.3.0",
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
    gender: Optional[str] = Field(default=None, examples=["Female"])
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


class KundliReadingRequest(BaseModel):
    planetary_data: dict[str, Any] = Field(
        ...,
        description="Structured planetary JSON returned by POST /api/kundli.",
    )


@app.get("/", include_in_schema=False)
def serve_ui():
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return api_info()


@app.get("/api/info")
def api_info() -> dict[str, object]:
    ollama_status = check_ollama_health()
    return {
        "service": "AI Astrology (Kundli) & Palmistry Backend",
        "status": "ok",
        "llm_provider": "ollama",
        "ollama_url": OLLAMA_GENERATE_URL,
        "ollama_status": ollama_status,
        "models": {
            "kundli": KUNDLI_MODEL,
            "palmistry": PALM_MODEL,
        },
        "endpoints": [
            "GET /",
            "POST /api/kundli",
            "POST /api/kundli-reading",
            "POST /api/kundli-reading/stream",
            "POST /api/palm-reading",
            "GET /health",
        ],
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.post("/api/kundli")
def kundli_endpoint(request: KundliRequest) -> dict[str, object]:
    """Calculate Vedic Kundli planetary positions and optionally generate a Hinglish AI reading."""
    try:
        planetary_data = calculate_kundli(
            dob=request.dob,
            birth_time=request.time,
            city=request.city,
            country=request.country,
            name=request.name,
            gender=request.gender,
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


@app.post("/api/kundli-reading")
def kundli_reading_endpoint(request: KundliReadingRequest) -> dict[str, object]:
    """Generate a Hinglish AI reading from pre-calculated Kundli planetary data."""
    try:
        ai_reading, ai_provider = generate_kundli_reading_with_meta(request.planetary_data)
    except OllamaServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "ai_status": "ok",
        "ai_provider": ai_provider,
        "prediction": ai_reading,
    }


@app.post("/api/kundli-reading/stream")
def kundli_reading_stream_endpoint(request: KundliReadingRequest) -> StreamingResponse:
    """Stream Hinglish AI Kundli reading tokens live from local Ollama."""

    def event_stream():
        try:
            for chunk in stream_kundli_reading(request.planetary_data):
                yield chunk
        except OllamaServiceError as exc:
            yield f"\n\n[Ollama Error] {exc}"

    return StreamingResponse(
        event_stream(),
        media_type="text/plain; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


class KundliPdfRequest(BaseModel):
    planetary_data: dict[str, Any] = Field(
        ...,
        description="Complete planetary JSON returned by POST /api/kundli.",
    )
    prediction: Optional[str] = Field(
        default="",
        description="Optional AI Hinglish prediction text to include in the PDF report.",
    )


@app.post("/api/kundli/pdf")
def kundli_pdf_endpoint(request: KundliPdfRequest) -> Response:
    """Generate and download a production-grade multi-page Vedic Kundli Patrika PDF."""
    try:
        pdf_bytes, filename = build_kundli_pdf(
            request.planetary_data,
            prediction_text=request.prediction or "",
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {exc}") from exc

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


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
