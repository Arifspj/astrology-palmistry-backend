# AI Astrology (Kundli) & Palmistry Backend (100% Local Ollama)

FastAPI backend & mobile-friendly Web UI running entirely on **local Ollama** (`llama3.1` + `minicpm-v`) with zero external LLM API keys:

- **Web UI (`static/`)**: Mobile-friendly frontend with interactive North Indian Diamond SVG Kundli Chart, house inspector, planetary table, and side-by-side OpenCV palm image enhancement preview.
- **Vedic Astrology (`astrology_engine.py`)**: `geopy` (Nominatim) geocoding + `timezonefinder` timezone lookup + `pyswisseph` with Lahiri Ayanamsa (`swe.SIDM_LAHIRI`).
- **Palmistry Preprocessing (`palmistry_engine.py`)**: OpenCV grayscale conversion, gentle bilateral denoising, CLAHE contrast enhancement, subtle unsharp-mask sharpening, and base64 encoding.
- **Local AI Service (`llm_service.py`)**: Connects strictly to local Ollama (`http://localhost:11434/api/generate`) using `llama3.1` for Hinglish Kundli readings and `minicpm-v` for Hinglish palm readings.
- **PDF Report Export (`pdf_generator.py`)**: Production-grade 4-page A4 Vedic Kundli Patrika PDF (vector Lagna & Chandra North Indian charts, Panchang, Numerology, Planets, Doshas, Vimshottari Dasha, Predictions, and Remedies) powered by `reportlab`.
- **FastAPI Server (`main.py`)**: Serves the Web UI at `GET /` plus `GET /api/info`, `POST /api/kundli`, `POST /api/kundli-reading/stream`, `POST /api/kundli/pdf`, `POST /api/palm-reading?include_preview=true`, and `GET /health`.
- **Google Colab T4 GPU Setup**: `colab_setup.ipynb` (with free Cloudflare Tunnel public URL) and `run_colab.sh`.

## Google Colab Setup (Free T4 GPU)

1. Open directly in Colab: `https://colab.research.google.com/github/Arifspj/astrology-palmistry-backend/blob/main/colab_setup.ipynb`
2. Select **Runtime -> Change runtime type -> T4 GPU** and click **Save**.
3. Click **Runtime -> Run all** (`Ctrl + F9`). Cell 7 prints a live `https://*.trycloudflare.com` URL you can open directly on your phone.

Or from a Colab/Linux GPU terminal:
```bash
chmod +x run_colab.sh
./run_colab.sh
```

## Local Quick Start

```bash
ollama serve
ollama pull llama3.1
ollama pull minicpm-v

pip install -r requirements.txt
python test_astrology.py
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Environment Variables (optional)

- `OLLAMA_GENERATE_URL` (default: `http://localhost:11434/api/generate`)
- `OLLAMA_KUNDLI_MODEL` (default: `llama3.1`)
- `OLLAMA_PALM_MODEL` (default: `minicpm-v`)
- `OLLAMA_TIMEOUT_SECONDS` (default: `180`)

## API Endpoints

- `GET /` — Mobile-friendly Web UI (North Indian Diamond Kundli Chart + Palm Reading)
- `GET /api/info` — Local Ollama configuration status
- `POST /api/kundli`
  ```json
  {
    "name": "Aarav",
    "dob": "1998-08-15",
    "time": "14:30",
    "city": "Patna",
    "country": "India"
  }
  ```
- `POST /api/palm-reading?include_preview=true` (`multipart/form-data` with field `file`)
- `GET /health`
