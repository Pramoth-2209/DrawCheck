# DrawCheck

**Automated Drawing-Based Project Measurement and Accuracy Verification System**

Upload an engineering drawing, capture the finished physical part, and get a
dimension-by-dimension accuracy report with PASS/FAIL status.

Final-year MCA project. Scope is locked to **planar mechanical parts** (plates,
brackets, flat models) so the full pipeline is achievable and demonstrable.

---

## Status

| Module | Description | State |
| ------ | ----------- | ----- |
| M0 | Foundation — FastAPI, SQLAlchemy, config, storage, tests | ✅ done |
| M1 | Drawing ingestion — JPG/PNG/PDF upload, 300 DPI rasterization, thumbnails | ✅ done |
| M2 | Drawing parameter extraction — dimension table + PDF text/OCR parsing | next |
| M3 | Calibration & rectification — ArUco marker, homography, px→mm | planned |
| M4 | Measurement engine — edges, contours, holes, angles | planned |
| M5 | Comparison & tolerance engine — deviation, accuracy %, PASS/FAIL | planned |
| M6 | Accuracy report — annotated image + PDF export | planned |

---

## Tech stack

**Backend:** Python 3.11 · FastAPI · SQLAlchemy 2.0 · Alembic · SQLite · PyMuPDF · Pillow
**Frontend:** React 19 · Vite · TypeScript · Tailwind CSS v4 · shadcn/ui · React Query · React Router

Everything is free and open source.

---

## Project layout

```
PG_FinalYear_Project/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # routers (health, drawings)
│   │   ├── core/            # config, logging
│   │   ├── db/              # engine, session, Base
│   │   ├── models/          # ORM models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # storage, ingestion
│   │   ├── utils/           # image helpers
│   │   └── main.py
│   ├── alembic/             # migrations
│   ├── tests/               # pytest suite
│   ├── storage/             # uploaded files (gitignored)
│   └── requirements*.txt
└── frontend/
    └── src/
        ├── components/      # ui/ (shadcn), layout, drawings, common
        ├── hooks/           # React Query hooks
        ├── lib/             # api client, formatters
        └── pages/           # Dashboard, Drawings, DrawingDetail
```

---

## Setup

### Backend

The virtual environment is already created at `backend/myenv` (Python 3.11).

```powershell
cd backend
.\myenv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env` if it does not exist, then run:

```powershell
uvicorn app.main:app --reload --port 8000
```

- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

- App: http://localhost:5173

Vite proxies `/api` to `http://127.0.0.1:8000`, so no CORS setup is needed in dev.

---

## API (v1)

| Method | Path | Description |
| ------ | ---- | ----------- |
| GET | `/health` | Liveness check |
| GET | `/api/v1/health/db` | Database reachability |
| POST | `/api/v1/drawings` | Upload JPG/PNG/PDF (max 20 MB) |
| GET | `/api/v1/drawings` | Paginated list |
| GET | `/api/v1/drawings/stats` | Counts by status |
| GET | `/api/v1/drawings/{id}` | Drawing metadata |
| GET | `/api/v1/drawings/{id}/file?variant=original\|thumb` | Serve image |
| DELETE | `/api/v1/drawings/{id}` | Delete record + files |

Uploads are validated by MIME type and size, stored under UUID names (no user
filenames touch the filesystem), and PDFs are rasterized at 300 DPI with PyMuPDF.

---

## Tests

```powershell
cd backend
.\myenv\Scripts\python.exe -m pytest
```

14 tests cover health, upload (PNG + PDF), MIME/size rejection, corrupt-file
handling, file serving, pagination, stats and deletion.

---

## Database notes

For development, tables are created automatically at startup
(`AUTO_CREATE_TABLES=true` in `.env`).

For production, set `AUTO_CREATE_TABLES=false` and use Alembic:

```powershell
alembic upgrade head
```

Do not use both at once on the same database — pick one.

---

## Roadmap notes

- **M2** will read the PDF text layer first (no OCR needed for CAD exports) and
  fall back to Tesseract only for scanned drawings.
- **M3** uses a self-generated printable ArUco board, so calibration costs nothing.
- Realistic measurement accuracy with a phone camera is **±0.5–1 mm on a 200 mm
  part**; demo parts should use ±1 mm or ±2 mm tolerances.
"# DrawCheck" 
