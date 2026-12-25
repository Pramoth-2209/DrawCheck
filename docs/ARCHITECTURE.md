# DrawCheck — Architecture

Automated Drawing-Based Project Measurement and Accuracy Verification System.

## 1. Overview

DrawCheck verifies a finished physical part against its engineering drawing:

```
drawing (PDF/PNG/JPG) ──► dimensions (nominal + tolerance)        [M1, M2]
                                   │
photo + ArUco marker ──► calibration ──► rectified top-down image  [M3]
                                   │
                     auto-detect / point picking ──► measurements  [M4]
                                   │
                     comparison & tolerance ──► PASS / FAIL        [M5]
                                   │
                     annotated image + PDF report                   [M6]
```

The scope is deliberately limited to **planar mechanical parts** (plates,
brackets, flat models) so that one calibrated top-down photo is sufficient.

## 2. Module map

| Module | Responsibility | Key files |
|---|---|---|
| M0 Foundation | Config, DB session, storage, logging, tests | `app/core/`, `app/db/`, `app/services/storage.py` |
| M1 Ingestion | Upload validation, PDF→PNG at 300 DPI, thumbnails | `app/services/ingestion.py`, `app/utils/images.py`, `app/api/v1/drawings.py` |
| M2 Extraction | Dimension table, PDF text-layer parser, manual CRUD | `app/services/parser.py`, `app/services/extraction.py`, `app/api/v1/dimensions.py` |
| M3 Calibration | ArUco board, marker detection, homography, rectification, quality gate | `app/services/aruco.py`, `app/api/v1/captures.py`, `app/api/v1/calibration.py` |
| M4 Measurement | Auto-detect outline & holes, manual point picking, angles | `app/services/measurement.py`, `app/api/v1/measurements.py` |
| M5 Comparison | Deviation, tolerance check, accuracy %, aggregates | `app/services/comparison.py` |
| M6 Report | Annotated image, PDF, JSON export, history | `app/services/report.py`, `app/api/v1/reports.py` |

Frontend (React + Vite + TypeScript + shadcn/ui) mirrors the modules:

| Page | Purpose |
|---|---|
| `/` Dashboard | Counts, recent drawings, build pipeline |
| `/drawings` | Upload, list, delete drawings |
| `/drawings/:id` | Preview, metadata, dimensions editor, captures |
| `/captures/:id` | Calibration result, measurement workspace, comparison, reports |
| `/reports/:id` | Saved report with annotated image and results table |

## 3. Data model

```
drawings 1──N dimensions
    │
    └──1──N captures 1──1 calibrations
                 │
                 ├──1──N measurements ──(optional)──► dimensions
                 │
                 └──1──N reports
```

| Table | Important columns |
|---|---|
| `drawings` | `original_name`, `mime_type`, `page_count`, `width_px`, `height_px`, `dpi`, `storage_path` (rasterized PNG), `thumb_path`, `original_path` (untouched upload), `status` |
| `dimensions` | `drawing_id`, `label`, `nominal`, `tol_plus`, `tol_minus`, `unit`, `kind`, `source` (manual/pdf_text/ocr), `confidence`, `bbox_*`, `raw_text`, `notes` |
| `captures` | `drawing_id`, `original_path`, `rectified_path`, `status`, `error_message` |
| `calibrations` | `capture_id` (unique), `marker_size_mm`, `px_per_mm` (rectified scale), `source_px_per_mm` (photo scale), `homography` (9 floats), `marker_px`, `sharpness`, `quality_score`, `warnings`, `marker_rect`, `rectified_width/height` |
| `measurements` | `capture_id`, `dimension_id` (nullable), `method` (auto/manual), `kind`, `value_mm`, `points` (rectified px), `label`, `confidence` |
| `reports` | `capture_id`, `drawing_id`, `title`, `summary` (JSON snapshot), `items` (JSON snapshot), `calibration` (JSON snapshot), `annotated_path`, `pdf_path` |

Conventions:

- **Tolerance**: `tol_minus` is a positive magnitude; the acceptable range is
  `[nominal − tol_minus, nominal + tol_plus]`.
- **Files are not stored in the database.** Only generated UUID filenames are
  stored; the bytes live in `backend/storage/`.
- **Reports are snapshots.** Editing measurements later does not change an
  existing report.

## 4. Algorithms

### 4.1 Dimension parsing (M2)

The PDF text layer is read with PyMuPDF (`page.get_text("dict")`). Each line is
normalised (unicode minus, `⌀`/`Ø`/`φ` → `Ø`, `×` → `x`) and matched against
ordered patterns:

| Pattern | Kind | Example |
|---|---|---|
| `qty x Ønum` | diameter | `2x Ø6` |
| `Ønum` | diameter | `Ø25` |
| `Rnum` | radius | `R10` |
| `num°` | angle | `45°` |
| `Mnum` | other (thread) | `M8` |
| `num [±tol \| +p/−m] [unit]` | linear | `120 ±0.5`, `120 +0.2/-0.1` |

Symbol-bearing patterns run first and claim their character span, so the generic
linear pattern cannot re-match digits inside them. Numbers preceded by
title-block keywords (`SCALE`, `REV`, `SHEET`, `DATE`, …) are skipped.
Bounding boxes are scaled from PDF points to pixels of the stored 300 DPI image.

### 4.2 Calibration and rectification (M3)

1. Detect ArUco markers (`DICT_4X4_50`) with `cv2.aruco.ArucoDetector`.
2. Pick the largest marker, refine its four corners with `cornerSubPix`.
3. Homography `H` maps photo pixels → millimetres, with the marker corners
   mapped to `(0,0) (S,0) (S,S) (0,S)` where `S` is the printed marker side.
4. The whole photo is warped into a top-down image at `px_per_mm = 5` (capped
   at 4000 px) using `shift · H`, where `shift` converts millimetres to output
   pixels.
5. Quality gate: marker size in pixels, sharpness (variance of the Laplacian),
   a 0–100 score and warnings.

### 4.3 Measurement (M4)

On the rectified image (marker masked out):

- Otsu threshold (inverted) → morphological close/open.
- Largest contour → `minAreaRect` → **outer length** and **outer width**.
- Other contours with circularity ≥ 0.85 and area ≥ a 2 mm hole → **holes**
  (centre + diameter via `minEnclosingCircle`); concentric duplicates merged.

Manual measurements are computed server-side from picked points:

```
linear / diameter / radius / position : |p2 − p1| / px_per_mm
angle                                 : angle at p2 between p1−p2 and p3−p2
```

### 4.4 Comparison (M5)

```
deviation      = measured − nominal
PASS           = −tol_minus ≤ deviation ≤ tol_plus
accuracy %     = 100 × (1 − |deviation| / nominal)     (floored at 0)
pass rate      = passed / measured × 100
RMS deviation  = sqrt(mean(deviation²))
overall acc.   = mean(accuracy %)
```

If several measurements are linked to one dimension, the latest one wins.

### 4.5 Report (M6)

- **Annotated image**: Pillow draws the measurement lines, labels and PASS/FAIL
  colours on the rectified image, with a header strip containing the summary.
- **PDF**: ReportLab platypus — title, summary tiles, annotated image, results
  table, calibration table, warnings.
- **JSON**: the snapshot (summary, items, calibration) for further analysis.

## 5. API summary

All endpoints are under `/api/v1`; interactive docs at `/docs`.

| Area | Endpoints |
|---|---|
| Drawings | `POST/GET /drawings`, `GET/DELETE /drawings/{id}`, `GET /drawings/{id}/file`, `GET /drawings/stats` |
| Dimensions | `GET/POST /drawings/{id}/dimensions`, `POST .../bulk`, `POST /drawings/{id}/extract`, `PATCH/DELETE /dimensions/{id}` |
| Calibration | `GET /calibration/board` |
| Captures | `POST/GET /drawings/{id}/captures`, `GET/DELETE /captures/{id}`, `GET /captures/{id}/file` |
| Measurements | `POST /captures/{id}/detect`, `GET/POST /captures/{id}/measurements`, `PATCH/DELETE /measurements/{id}`, `GET /captures/{id}/comparison` |
| Reports | `POST/GET /captures/{id}/reports`, `GET/DELETE /reports/{id}`, `GET /reports/{id}/pdf`, `/image`, `/json` |

## 6. Tech stack

- **Backend**: Python 3.11, FastAPI, SQLAlchemy 2.0, Alembic, SQLite, PyMuPDF,
  Pillow, OpenCV (contrib), NumPy, ReportLab.
- **Frontend**: React 19, Vite, TypeScript, Tailwind CSS v4, shadcn/ui (Base UI),
  TanStack Query, React Router, react-dropzone, sonner.
- **Testing**: pytest (70 tests), ruff.

## 7. Testing

- `backend/tests/` — unit and API tests with an isolated SQLite database and
  storage folder per test.
- `backend/scripts/evaluate.py` — synthetic accuracy benchmark (MAE, MAPE,
  repeatability) → `docs/evaluation_results.md`.
- `backend/scripts/seed_demo.py` — populates a running instance with a complete
  demo project.
