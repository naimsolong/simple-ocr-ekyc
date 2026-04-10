# Malaysian E-KYC OCR Verification System

A FastAPI-based system for verifying Malaysian identity documents using OCR and liveness detection.

## Overview

This system performs Optical Character Recognition (OCR) on Malaysian IC (NRIC) cards and Passports, extracts relevant data, and verifies identity through face comparison liveness detection.

**Volume:** Designed for <1,000 verifications/month

## Features

### Document Scanning
- **Malaysian IC (NRIC)** - Extracts name, IC number, address, and photo from IC front/back
- **Passport** - Extracts MRZ (Machine Readable Zone) data using ICAO Doc 9303 standard

### OCR Engines (Feature Flag Toggle)
| Engine | Description |
|--------|-------------|
| Tesseract | Self-hosted, free, runs locally |
| Google Cloud Vision | Cloud-based, higher accuracy |

### Liveness Detection
- Compares face from document photo with a selfie
- Uses `face_recognition` library
- Confidence threshold: 0.6

### Data Validation
- **NRIC**: 12-digit format (`YYMMDD-SS-NNNN`) with Malaysian checksum validation
- **Passport**: MRZ TD3 format parsing

## Tech Stack

- **Framework**: Python 3.11+ with FastAPI
- **Database**: MySQL 8.0 (SQLAlchemy ORM)
- **OCR**: Tesseract OCR / Google Cloud Vision
- **Image Processing**: OpenCV, Pillow
- **MRZ Parsing**: `mrz` package
- **Face Comparison**: `face_recognition`
- **Container**: Docker & Docker Compose

## Project Structure

```
simple-ocr-ekyc/
├── app/
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Configuration & feature flags
│   ├── api/
│   │   ├── deps.py            # FastAPI dependencies
│   │   └── routes/            # API endpoints
│   │       ├── upload.py      # POST /api/v1/upload
│   │       ├── process.py     # POST /api/v1/process/{verification_id}
│   │       ├── result.py       # GET /api/v1/result/{verification_id}
│   │       ├── liveness.py     # POST /api/v1/liveness/{verification_id}
│   │       └── health.py       # GET /api/v1/health
│   ├── core/
│   │   ├── models.py          # Pydantic models, enums
│   │   ├── exceptions.py      # Custom exceptions
│   │   └── security.py        # File validation utilities
│   ├── services/
│   │   ├── ocr/              # OCR engine abstraction
│   │   ├── preprocessing/    # OpenCV preprocessing pipeline
│   │   ├── parsing/          # NRIC & MRZ parsing
│   │   └── liveness/         # Face comparison service
│   └── db/
│       ├── database.py        # MySQL connection
│       └── models.py          # SQLAlchemy ORM models
├── scripts/
│   ├── init_db.py             # Database initialization
│   └── init_db.sql            # MySQL schema
├── tests/                      # Unit tests
├── docker-compose.yml           # Docker orchestration
├── Dockerfile                  # Container image
├── requirements.txt            # Python dependencies
└── README.md
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/upload?document_type=ic_front\|ic_back\|passport` | Upload document image |
| POST | `/api/v1/process/{verification_id}` | Trigger OCR processing |
| GET | `/api/v1/result/{verification_id}` | Get verification result |
| POST | `/api/v1/liveness/{verification_id}` | Submit selfie for face comparison |
| GET | `/api/v1/health` | Health check with OCR engine status |

### API Flow

```
┌─────────┐    ┌──────────┐    ┌────────┐    ┌──────────┐    ┌────────────┐
│ Upload  │ -> │ Process  │ -> │ Result │ -> │ Selfie   │ -> │ Final      │
│ Document│    │ (OCR)    │    │        │    │ (Liveness)│    │ Result     │
└─────────┘    └──────────┘    └────────┘    └──────────┘    └────────────┘
```

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OCR_ENGINE` | `tesseract` | OCR engine: `tesseract` or `google_vision` |
| `GOOGLE_APPLICATION_CREDENTIALS` | - | Path to GCP credentials (for Google Vision) |
| `TESSERACT_CMD` | - | Path to tesseract binary |
| `MYSQL_HOST` | `localhost` | MySQL host |
| `MYSQL_PORT` | `3306` | MySQL port |
| `MYSQL_USER` | `ekyc_user` | MySQL username |
| `MYSQL_PASSWORD` | - | MySQL password |
| `MYSQL_DATABASE` | `ekyc_db` | Database name |
| `ENVIRONMENT` | `development` | `development` or `production` |

## Getting Started

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Tesseract OCR (for self-hosted OCR)
- Google Cloud Vision credentials (for cloud OCR)

### Local Development

1. **Clone and setup environment**
```bash
git clone <repository-url>
cd simple-ocr-ekyc
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Setup MySQL database**
```bash
# Using Docker
docker-compose up -d mysql

# Or directly
mysql -u root -p < scripts/init_db.sql
```

3. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. **Run the application**
```bash
uvicorn app.main:app --reload
```

### Docker Deployment

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f app

# Stop services
docker-compose down
```

The API will be available at `http://localhost:8000`

### Running Tests

```bash
pytest tests/ -v
```

## Testing with Postman

Import the **"E-KYC OCR API"** collection from Postman containing:

- Health Check
- Upload IC Front/Back
- Upload Passport
- Process Verification
- Get Result
- Submit Selfie (Liveness)

## Database Schema

### Tables

- **`verification`** - Main verification records
- **`verification_image`** - Uploaded document images
- **`extracted_data`** - OCR extracted data (JSON)
- **`liveness_result`** - Face comparison results

See `scripts/init_db.sql` for complete schema.

## OCR Engine Selection

Switch between OCR engines by setting `OCR_ENGINE` environment variable:

```bash
# Self-hosted (default)
OCR_ENGINE=tesseract

# Cloud-based
OCR_ENGINE=google_vision
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

## License

MIT License
