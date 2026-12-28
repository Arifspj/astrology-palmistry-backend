"""Palm image preprocessing engine using OpenCV for clearer palm line analysis."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

import cv2
import numpy as np


def enhance_palm_image(
    image_bytes: bytes,
    max_dimension: int = 1280,
    clahe_clip_limit: float = 2.5,
    clahe_tile_grid_size: tuple[int, int] = (8, 8),
    sharpen_strength: float = 0.6,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Decode and enhance a palm image to make Heart, Head, and Life lines clearer.

    Steps:
    1. Decode raw bytes into an image matrix.
    2. Resize proportionally if larger than ``max_dimension``.
    3. Convert to grayscale.
    4. Denoise slightly while preserving edges (bilateral filter).
    5. Apply CLAHE (Contrast Limited Adaptive Histogram Equalization).
    6. Apply subtle unsharp-mask sharpening.
    """
    if not image_bytes:
        raise ValueError("Uploaded image is empty.")

    np_buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(np_buffer, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Could not decode image. Upload a valid JPG, PNG, or WebP file.")

    orig_height, orig_width = image.shape[:2]

    # Downscale oversized photos so vision inference stays fast and sharp.
    scale = 1.0
    longest_side = max(orig_height, orig_width)
    if longest_side > max_dimension:
        scale = max_dimension / float(longest_side)
        new_width = int(round(orig_width * scale))
        new_height = int(round(orig_height * scale))
        image = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Gentle edge-preserving denoising reduces skin texture noise before contrast boost.
    denoised = cv2.bilateralFilter(gray, d=5, sigmaColor=35, sigmaSpace=35)

    # CLAHE boosts local contrast of palm creases across uneven lighting.
    clahe = cv2.createCLAHE(clipLimit=clahe_clip_limit, tileGridSize=clahe_tile_grid_size)
    contrast_enhanced = clahe.apply(denoised)

    # Subtle unsharp mask avoids harsh halos around lines.
    blurred = cv2.GaussianBlur(contrast_enhanced, (0, 0), sigmaX=1.2)
    sharpened = cv2.addWeighted(
        contrast_enhanced,
        1.0 + sharpen_strength,
        blurred,
        -sharpen_strength,
        0,
    )

    proc_height, proc_width = sharpened.shape[:2]
    metadata = {
        "original_size": {"width": orig_width, "height": orig_height},
        "processed_size": {"width": proc_width, "height": proc_height},
        "scale_factor": round(scale, 4),
        "color_mode": "grayscale",
        "clahe": {
            "clip_limit": clahe_clip_limit,
            "tile_grid_size": list(clahe_tile_grid_size),
        },
        "sharpen_strength": sharpen_strength,
    }
    return sharpened, metadata


def preprocess_palm_image_to_base64(
    image_bytes: bytes,
    output_format: str = ".jpg",
    jpeg_quality: int = 92,
) -> dict[str, Any]:
    """Enhance an uploaded palm image and return its base64-encoded payload and metadata."""
    fmt = output_format.lower()
    if not fmt.startswith("."):
        fmt = f".{fmt}"
    if fmt not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("output_format must be '.jpg', '.jpeg', or '.png'.")

    enhanced, metadata = enhance_palm_image(image_bytes)

    encode_params: list[int] = []
    if fmt in {".jpg", ".jpeg"}:
        encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality]
        mime_type = "image/jpeg"
    else:
        mime_type = "image/png"

    success, encoded = cv2.imencode(fmt, enhanced, encode_params)
    if not success:
        raise RuntimeError("Failed to encode processed palm image.")

    image_base64 = base64.b64encode(encoded.tobytes()).decode("utf-8")
    return {
        "image_base64": image_base64,
        "mime_type": mime_type,
        "byte_size": int(encoded.size),
        "metadata": metadata,
    }


def preprocess_palm_file(file_path: str | Path) -> dict[str, Any]:
    """Convenience helper to load and preprocess a palm image from disk."""
    path = Path(file_path)
    return preprocess_palm_image_to_base64(path.read_bytes())
