# Selfie Validation System

Full-stack selfie validation with face detection, liveness detection, image quality checks, and Pinecone-powered identity matching.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   Next.js Frontend                       │
│  CameraCapture ──► SelfieValidationPage ──► Results UI  │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP (multipart/form-data)
                         ▼
┌─────────────────────────────────────────────────────────┐
│               FastAPI Backend (Python)                   │
│                                                          │
│  POST /api/v1/selfie/validate                           │
│  POST /api/v1/selfie/register                           │
│  POST /api/v1/selfie/match                              │
│  DELETE /api/v1/selfie/user/{user_id}                   │
│                                                          │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │   DeepFace  │  │ OpenCV LBP / │  │    Pinecone   │  │
│  │ Face Detect │  │  Liveness    │  │  512-dim vec  │  │
│  │ + Embedding │  │  Analysis    │  │   similarity  │  │
│  └─────────────┘  └──────────────┘  └───────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## Validation Pipeline

| Step | Method | What it checks |
|------|--------|----------------|
| **Face Detection** | DeepFace (RetinaFace) | Is a face present? Exactly one face? Confidence ≥ 85% |
| **Liveness** | LBP texture + FFT frequency analysis + DeepFace anti-spoofing | Real person vs printed photo or screen |
| **Quality — Blur** | Laplacian variance | Image sharpness score |
| **Quality — Brightness** | HSV V-channel mean | Too dark or overexposed |
| **Quality — Face Size** | Bounding box area / image area | Face must be ≥ 10% of frame |
| **Quality — Head Angle** | Haar cascade eye detection | Tilt must be ≤ 30° |
| **Identity Match** | Facenet512 → Pinecone cosine similarity | Matches against stored embeddings (optional) |

---

## Project Structure

```
selfie-validation/
├── backend/
│   ├── main.py                        # FastAPI app entry point
│   ├── config.py                      # Settings via .env
│   ├── schemas.py                     # Pydantic request/response models
│   ├── requirements.txt
│   ├── .env.example
│   ├── routers/
│   │   └── selfie.py                  # All selfie endpoints
│   └── services/
│       ├── face_service.py            # DeepFace detection + embedding
│       ├── liveness_service.py        # LBP + FFT liveness checks
│       ├── quality_service.py         # Blur / brightness / size / angle
│       └── pinecone_service.py        # Pinecone upsert / query / delete
│
└── frontend/
    ├── .env.local.example
    ├── lib/
    │   ├── selfieApi.ts               # Typed API client
    │   └── useCamera.ts               # Camera hook (start/capture/retake)
    ├── components/
    │   ├── CameraCapture.tsx          # Camera UI with oval face guide
    │   └── ValidationResults.tsx      # Detailed results display
    └── app/
        └── selfie-validation/
            └── page.tsx               # Main page (validate / register / match)
```

---

## Setup

### Prerequisites

- Python 3.10+
- Node.js 18+
- [Pinecone account](https://www.pinecone.io/) (free tier works)
- A webcam (or image upload)

---

### Backend

```bash
cd backend

# 1. Create virtualenv
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env and set your PINECONE_API_KEY

# 4. Run server
python main.py
# API available at http://localhost:8000
# Docs at http://localhost:8000/docs
```

**First run note:** DeepFace will automatically download model weights (~400MB) the first time a validation runs. This is normal.

---

### Frontend

```bash
cd frontend

# 1. Install dependencies
npm install

# 2. Configure environment
cp .env.local.example .env.local

# 3. Run dev server
npm run dev
# App available at http://localhost:3000/selfie-validation
```

Make sure your `next.config.js` / `next.config.ts` includes the `@` path alias:
```js
// next.config.ts
const nextConfig = {};
export default nextConfig;
```

And your `tsconfig.json` includes:
```json
{
  "compilerOptions": {
    "paths": {
      "@/*": ["./*"]
    }
  }
}
```

---

## API Reference

### `POST /api/v1/selfie/validate`

Runs the full validation pipeline.

**Form fields:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `file` | File | ✓ | JPEG/PNG selfie image |
| `check_identity` | bool | | Run Pinecone identity match (default: false) |
| `user_id` | string | | Filter Pinecone search to specific user |

**Response:**
```json
{
  "overall_status": "pass",
  "face_detection": { "detected": true, "confidence": 0.97, "face_count": 1, ... },
  "liveness": { "is_live": true, "confidence": 0.88, "spoofing_detected": false, ... },
  "quality": { "blur_score": 245.3, "brightness": 142.0, "face_size_ratio": 0.21, ... },
  "identity_match": { "matched": true, "similarity_score": 0.93, ... },
  "processing_time_ms": 1842.5,
  "summary": "All checks passed."
}
```

---

### `POST /api/v1/selfie/register`

Enrolls a face into Pinecone.

**Form fields:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `file` | File | ✓ | Clear selfie |
| `user_id` | string | ✓ | Unique user identifier |
| `metadata` | string | | JSON string with extra metadata |

---

### `POST /api/v1/selfie/match`

Matches a selfie against Pinecone embeddings.

**Form fields:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `file` | File | ✓ | Selfie to match |
| `user_id` | string | | Limit search to a specific user |

---

### `DELETE /api/v1/selfie/user/{user_id}`

Deletes all stored embeddings for a user (GDPR compliance).

---

## Configuration

All thresholds are adjustable in `.env`:

```env
PINECONE_API_KEY=...
PINECONE_INDEX_NAME=selfie-embeddings
PINECONE_ENVIRONMENT=us-east-1

FACE_CONFIDENCE_THRESHOLD=0.85   # Min face detection confidence
LIVENESS_THRESHOLD=0.75          # Min liveness score
IDENTITY_MATCH_THRESHOLD=0.80    # Min cosine similarity for a match
BLUR_THRESHOLD=100.0             # Laplacian variance (lower = blurrier)
MIN_BRIGHTNESS=50.0              # 0-255 scale
MAX_BRIGHTNESS=220.0
MIN_FACE_SIZE_RATIO=0.10         # Face must be ≥ 10% of image area
MAX_HEAD_ANGLE_DEGREES=30.0      # Max head tilt
```

---

## Pinecone Index

The index is created automatically on first startup with:
- **Dimension:** 512 (Facenet512)
- **Metric:** Cosine similarity
- **Cloud:** AWS serverless

To use a different embedding model, update `EMBEDDING_MODEL` in `.env` and set `EMBEDDING_DIM` to match:
| Model | Dim |
|-------|-----|
| `Facenet512` (default) | 512 |
| `Facenet` | 128 |
| `ArcFace` | 512 |
| `VGG-Face` | 2622 |

---

## Notes

- **Liveness is passive** — no challenge-response (blinking/nodding). For higher security, integrate a dedicated liveness SDK (e.g., AWS Rekognition, iProov, FaceTec).
- **Pinecone Starter plan** does not support `delete_by_filter` — the delete endpoint queries first, then deletes by ID. On paid plans, this can be simplified.
- **CORS** is set to `http://localhost:3000` in development. Update `allow_origins` in `main.py` for production.
#   f a c e - r e c o g n i z e r  
 