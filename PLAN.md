# Malaysian E-KYC OCR System - Implementation Plan

## Context
Build a Malaysian E-KYC OCR verification system for <1,000 verifications/month. The system supports Malaysian IC (NRIC) front/back and Passport (MRZ) OCR with dual OCR engine support (Tesseract self-hosted or Google Cloud Vision), liveness detection via face comparison, and a FastAPI-based REST API.

---

## 1. Project Structure

```
simple-ocr-ekyc/
├── app/
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Configuration & feature flags
│   ├── api/
│   │   ├── deps.py            # FastAPI dependencies
│   │   └── routes/            # API endpoints
│   │       ├── upload.py      # POST /api/v1/upload
│   │       ├── process.py      # POST /api/v1/process/{verification_id}
│   │       ├── result.py       # GET /api/v1/result/{verification_id}
│   │       ├── liveness.py     # POST /api/v1/liveness/{verification_id}
│   │       └── health.py       # GET /api/v1/health
│   ├── core/
│   │   ├── models.py          # Pydantic models, enums
│   │   ├── exceptions.py      # Custom exceptions
│   │   └── security.py        # File validation utilities
│   ├── services/
│   │   ├── ocr/
│   │   │   ├── base.py         # OCR engine abstraction (strategy pattern)
│   │   │   ├── tesseract.py   # Tesseract 5 implementation
│   │   │   ├── google_vision.py # Google Cloud Vision implementation
│   │   │   └── engine.py      # OCR engine selector (feature flag)
│   │   ├── preprocessing/
│   │   │   └── pipeline.py    # OpenCV preprocessing pipeline
│   │   ├── parsing/
│   │   │   ├── nric.py        # NRIC parsing & validation
│   │   │   ├── mrz.py         # MRZ parsing for passport
│   │   │   └── extractor.py   # Data field extraction
│   │   └── liveness/
│   │       └── checker.py     # Face comparison service
│   └── db/
│       ├── database.py         # MySQL connection
│       ├── models.py           # SQLAlchemy ORM models
│       └── repositories/
│           └── verification.py # Repository pattern for CRUD
├── scripts/
│   ├── init_db.py              # Database initialization script
│   └── init_db.sql             # MySQL schema
├── tests/
│   ├── conftest.py             # Pytest fixtures
│   └── unit/
│       ├── test_nric.py       # NRIC validation tests
│       ├── test_mrz.py        # MRZ parsing tests
│       ├── test_models.py     # Pydantic model tests
│       └── test_ocr_engine.py # OCR engine tests
├── uploads/                     # Temporary file storage
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── PLAN.md
```

---

## 2. API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/upload?document_type=ic_front\|ic_back\|passport` | Upload document image |
| POST | `/api/v1/process/{verification_id}` | Trigger OCR processing (background) |
| GET | `/api/v1/result/{verification_id}` | Get verification result |
| POST | `/api/v1/liveness/{verification_id}` | Submit selfie for face comparison |
| GET | `/api/v1/health` | Health check with OCR engine status |

**Flow**: Upload → Process → Poll Result → Submit Selfie → Final Result with liveness

---

## 3. Core Components

### Feature Flag (config.py)
- `OCR_ENGINE=tesseract|google_vision` - toggles between OCR engines
- `GOOGLE_APPLICATION_CREDENTIALS` - path to GCP credentials
- `TESSERACT_CMD` - path to tesseract binary
- `MYSQL_HOST/PORT/USER/PASSWORD/DATABASE` - MySQL connection

### OCR Engine Strategy Pattern
- `OCREngineSelector.get_engine()` returns Tesseract or Google Vision based on config
- Both implement same interface: `extract_text()`, `extract_text_and_regions()`

### Data Extraction
- **NRIC**: 12-digit format `YYMMDD-SS-NNNN` with Malaysian checksum validation
- **Passport**: MRZ TD3 format using `mrz` Python package

### Liveness Detection
- `face_recognition` library for face comparison
- Extracts face from IC photo, compares with selfie
- Returns confidence score (threshold: 0.6)

### Image Preprocessing
- OpenCV pipeline: grayscale → resize → adaptive thresholding → denoise → deskew

---

## 4. Dependencies

```
fastapi
uvicorn
pydantic
pydantic-settings
python-multipart
SQLAlchemy
PyMySQL
pytesseract
opencv-python-headless
Pillow
face-recognition
mrz
google-cloud-vision
python-dotenv
pyyaml
pytest
pytest-asyncio
httpx
```

---

## 5. Critical Files

| File | Purpose |
|------|---------|
| `app/config.py` | Feature flag `OCR_ENGINE`, MySQL config, env vars |
| `app/services/ocr/base.py` | OCR engine protocol |
| `app/services/ocr/engine.py` | Selector with strategy pattern |
| `app/services/parsing/nric.py` | NRIC regex & checksum validation |
| `app/services/parsing/mrz.py` | Passport MRZ parsing |
| `app/services/liveness/checker.py` | Face comparison |
| `app/services/preprocessing/pipeline.py` | OpenCV preprocessing |
| `app/main.py` | FastAPI app + route registration |
| `app/db/models.py` | SQLAlchemy ORM models |
| `app/api/routes/*.py` | API endpoint handlers |

---

## 6. Verification Steps

1. Run `docker-compose up -d` to start MySQL and app
2. Or run `python scripts/init_db.py` to initialize MySQL directly
3. Run `uvicorn app.main:app --reload` to start server
4. Test upload: `curl -X POST http://localhost:8000/api/v1/upload`
5. Toggle OCR engine in `.env`: `OCR_ENGINE=google_vision`
6. Run tests: `pytest tests/ -v`

---

## 7. Implementation Order

1. Project scaffolding & dependencies ✅
2. Config & database setup ✅
3. OCR engine abstraction (base + selector) ✅
4. Tesseract implementation + preprocessing ✅
5. Google Vision implementation ✅
6. NRIC parsing & validation ✅
7. MRZ parsing ✅
8. Liveness checker ✅
9. API routes ✅
10. Tests ✅
