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
| M2 | Drawing parameter extraction — dimension table, PDF text-layer parser, manual entry | ✅ done |
| M3 | Calibration & rectification — ArUco board, homography, px→mm, quality gate | ✅ done |
| M4 | Measurement engine — auto-detect outline & holes, manual point picking, angles | ✅ done |
| M5 | Comparison & tolerance engine — deviation, accuracy %, PASS/FAIL, aggregates | ✅ done |
| M6 | Accuracy report — annotated image, PDF + JSON export, report history | ✅ done |
| E | Evaluation & hardening — synthetic benchmark, demo seed, docs | ✅ done |

**All modules are complete.** See `docs/` for the architecture, user manual,
demo script and evaluation results.

---

## Tech stack

**Backend:** Python 3.11 · FastAPI · SQLAlchemy 2.0 · Alembic · SQLite · PyMuPDF · Pillow · OpenCV (contrib) · NumPy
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
| DELETE | `/api/v1/drawings/{id}` | Delete record + files (cascades dimensions & captures) |
| GET | `/api/v1/drawings/{id}/dimensions` | List dimensions |
| POST | `/api/v1/drawings/{id}/dimensions` | Add a dimension manually |
| POST | `/api/v1/drawings/{id}/dimensions/bulk` | Accept extracted proposals |
| POST | `/api/v1/drawings/{id}/extract` | Propose dimensions from the PDF text layer |
| PATCH | `/api/v1/dimensions/{id}` | Edit a dimension |
| DELETE | `/api/v1/dimensions/{id}` | Delete a dimension |
| GET | `/api/v1/calibration/board?marker_size_mm=50` | Printable A4 ArUco board (PDF) |
| POST | `/api/v1/drawings/{id}/captures` | Upload a photo → detect marker → rectify |
| GET | `/api/v1/drawings/{id}/captures` | List captures |
| GET | `/api/v1/captures/{id}` | Capture + calibration result |
| GET | `/api/v1/captures/{id}/file?variant=original\|rectified` | Serve photo / rectified image |
| DELETE | `/api/v1/captures/{id}` | Delete capture + files |
| POST | `/api/v1/captures/{id}/detect` | Auto-detect outline & holes (replaces unlinked auto results) |
| GET | `/api/v1/captures/{id}/measurements` | List measurements |
| POST | `/api/v1/captures/{id}/measurements` | Manual measurement from picked points (value computed server-side) |
| PATCH | `/api/v1/measurements/{id}` | Link/unlink a dimension, rename |
| DELETE | `/api/v1/measurements/{id}` | Delete a measurement |
| GET | `/api/v1/captures/{id}/comparison` | Per-dimension PASS/FAIL results + summary |
| POST | `/api/v1/captures/{id}/reports` | Generate a report (annotated image + PDF + snapshot) |
| GET | `/api/v1/captures/{id}/reports` | List reports for a capture |
| GET | `/api/v1/reports/{id}` | Report detail (snapshot) |
| GET | `/api/v1/reports/{id}/pdf` | Download the PDF report |
| GET | `/api/v1/reports/{id}/image` | Annotated capture image |
| GET | `/api/v1/reports/{id}/json` | JSON export |
| DELETE | `/api/v1/reports/{id}` | Delete a report + files |

Uploads are validated by MIME type and size, stored under UUID names (no user
filenames touch the filesystem), and PDFs are rasterized at 300 DPI with PyMuPDF.

### M2 — dimension extraction

- **PDF text layer first** (PyMuPDF) — no OCR needed for CAD exports. Parses
  `120`, `120 ±0.5`, `120 +0.2/-0.1`, `Ø25`, `2x Ø6`, `R10`, `45°`, `M8`, `120 mm`
  and ignores title-block noise (`SCALE 1:5`, `REV 2`, dates).
- Proposals are returned with a confidence score and bounding box; nothing is
  saved until the user accepts them.
- Image drawings have no text layer → the API returns a clear message and the
  user adds dimensions manually.
- Tolerance convention: `tol_minus` is a positive magnitude, so the acceptable
  range is `[nominal − tol_minus, nominal + tol_plus]`.

### M3 — calibration & rectification

1. Download the ArUco board PDF (`DICT_4X4_50`, marker side = 50 mm by default)
   and print at **100% scale**.
2. Place the marker flat on the same plane as the part, fully visible.
3. Upload the photo with the printed marker size in millimetres.
4. The backend detects the marker, refines its corners to sub-pixel accuracy,
   computes the homography photo→mm, and warps the photo into a top-down
   rectified image at **5 px/mm** (capped at 4000 px).
5. A quality gate reports marker size in pixels, sharpness (Laplacian variance),
   a 0–100 quality score and human-readable warnings.

Stored per calibration: `homography` (3×3), `px_per_mm` (rectified scale),
`source_px_per_mm` (photo scale), `marker_px`, `sharpness`, `quality_score`,
`warnings`, `marker_rect` (where the marker sits in the rectified image, masked
out during detection), `rectified_width`, `rectified_height`.

### M4 — measurement engine

All geometry runs on the rectified image at 5 px/mm.

- **Auto-detect** (`POST /captures/{id}/detect`): masks the marker → Otsu
  threshold → largest contour → `minAreaRect` gives **outer length** and
  **outer width**; remaining contours with circularity ≥ 0.85 give **holes**
  (centre + diameter). Concentric rings from outline drawings are merged.
- **Manual picking**: the capture page shows the rectified image with an SVG
  overlay. Pick a dimension, click 2 points (3 for angles), see a live value
  preview, save. The server recomputes the value from the points and `px_per_mm`.
- **Primitives** (`app/services/measurement.py`): `distance_mm`, `angle_deg`,
  `measure_points`.
- Measurements are stored in the `measurements` table with `method`
  (`auto`/`manual`), `kind`, `value_mm`, `points` (rectified px) and an optional
  `dimension_id` link.

### M5 — comparison & tolerance engine

Pure functions in `app/services/comparison.py`:

```
deviation      = measured - nominal
PASS           = -tol_minus <= deviation <= tol_plus
accuracy %     = 100 * (1 - |deviation| / nominal)   (floored at 0)
pass rate      = passed / measured * 100
RMS deviation  = sqrt(mean(deviation^2))
overall acc.   = mean(accuracy %)
```

If several measurements are linked to one dimension, the latest one wins.
`GET /captures/{id}/comparison` returns per-dimension items (nominal, measured,
deviation, accuracy %, status, measurement id) and a summary (passed, failed,
unmeasured, pass rate, max |deviation|, RMS deviation, overall accuracy).

### M6 — accuracy report

`POST /captures/{id}/reports` snapshots the comparison and produces:

- **Annotated capture** (Pillow): measurement lines coloured green (PASS), red
  (FAIL) or blue (unlinked), with labels and a summary header strip.
- **PDF** (ReportLab): title, summary tiles, annotated image, results table,
  calibration table and warnings.
- **JSON export**: the snapshot for further analysis.

Reports are immutable snapshots — editing measurements later does not change an
existing report. The UI adds an *Accuracy report* card on the capture page and a
report page at `/reports/:id` with PDF / JSON downloads.

## Scripts

```powershell
cd backend
.\myenv\Scripts\python.exe scripts\evaluate.py    # synthetic benchmark -> docs/evaluation_results.md
.\myenv\Scripts\python.exe scripts\seed_demo.py   # populate a running app with a full demo project
```

`seed_demo.py` needs the backend running; it prints the URLs of the drawing,
capture and report it creates.

## Documentation

| File | Contents |
|---|---|
| `docs/ARCHITECTURE.md` | Module map, data model, algorithms, API summary |
| `docs/USER_MANUAL.md` | Step-by-step usage and troubleshooting |
| `docs/DEMO_SCRIPT.md` | Viva walkthrough and likely questions |
| `docs/evaluation_results.md` | Synthetic benchmark results (MAE, MAPE, repeatability) |

---

## Tests

```powershell
cd backend
.\myenv\Scripts\python.exe -m pytest
```

70 tests cover health, upload (PNG + PDF), MIME/size rejection, corrupt-file
handling, file serving, pagination, stats, deletion, the dimension parser,
dimension CRUD/extraction, ArUco board generation, calibration/rectification,
graceful failure without a marker, the comparison engine (boundaries,
asymmetric tolerances, aggregates), auto-detection of outline and holes, manual
measurements, angles, linking/unlinking, cascade behaviour and report
generation/downloads/snapshots.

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

- OCR for scanned drawings (Tesseract) is a planned fallback after the PDF text
  layer; it is not required for CAD-exported PDFs.
- Realistic measurement accuracy with a phone camera is **±0.5–1 mm on a 200 mm
  part**; demo parts should use ±1 mm or ±2 mm tolerances. The synthetic
  benchmark in `docs/evaluation_results.md` reports MAE ≈ 0.4 mm / MAPE ≈ 1.1%.
- Resetting the dev database: delete `backend/app.db` and `backend/storage/*`;
  tables are recreated on the next startup. The backend logs a warning at
  startup if the database schema is older than the models.
"# DrawCheck" 
