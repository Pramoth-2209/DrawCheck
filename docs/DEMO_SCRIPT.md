# DrawCheck — Demo Script (viva walkthrough)

A 5–7 minute walkthrough for the final-year project demonstration.

## Before the demo

1. Start the app: `.\dev.ps1`
2. (Optional) Seed a complete demo project:
   ```powershell
   cd backend
   .\myenv\Scripts\python.exe scripts\seed_demo.py
   ```
   This creates a drawing, dimensions, a calibrated capture, measurements and a
   report, and prints the URLs to open.
3. Have ready: the printed ArUco marker (50 mm), a flat part with a known
   dimension, and a ruler/caliper.
4. Open http://localhost:5173.

## Walkthrough

### 1. The problem (30 s)

> "A drawing specifies dimensions and tolerances. After manufacturing, someone
> has to check the finished part against them. DrawCheck automates that check
> from a single photograph with a printed calibration marker."

### 2. Upload the drawing (30 s)

**Drawings → Upload drawing** → choose a PDF with dimension callouts.

Point out: the PDF is rasterized at 300 DPI, a thumbnail is generated, and the
original file is kept for text extraction.

### 3. Extract dimensions (45 s)

Open the drawing → **Extract from drawing**.

> "DrawCheck reads the PDF text layer — no OCR needed for CAD exports — and
> proposes dimension callouts with confidence scores. Nothing is saved until I
> accept it."

Show `120 ±0.5`, `Ø25`, `R10`, `45°` in the proposal list. Accept them.

> "Title-block noise like SCALE 1:5 or REV 2 is deliberately ignored."

Add one manual dimension to show the editor.

### 4. Calibrate the photo (60 s)

In **Capture & calibrate** → **Marker PDF** → show the printable ArUco board.

> "The marker is the bridge between pixels and millimetres. One marker gives
> four corners, which is enough to compute a homography — that corrects both
> scale and perspective."

Upload a photo with the marker visible, enter the printed marker size → **Calibrate photo**.

Open the capture. Show:
- original vs rectified image;
- quality score, photo scale, rectified scale, sharpness, warnings.

> "The quality gate rejects bad photos before any measurement happens."

### 5. Measure (90 s)

Click **Detect features**.

> "The engine masks the marker, thresholds the image, takes the largest contour
> for the outer outline and circular contours for holes."

Show the blue lines and values on the image.

Then demonstrate manual picking:
1. Choose a dimension in **Measure against**.
2. Click two points on the rectified image.
3. Show the live preview → **Save measurement**.

> "Manual picking is the semi-automatic fallback: the user identifies the
> feature, the system computes the value at 5 pixels per millimetre."

Link the detected features to their dimensions using the dropdowns.

### 6. Compare (45 s)

Scroll to **Accuracy results**.

> "Each dimension is compared with its measured value: deviation, accuracy
> percentage, and PASS or FAIL against the tolerance. The summary gives pass
> rate, overall accuracy and RMS deviation."

Point out one PASS and one FAIL (if present).

### 7. Report (30 s)

**Generate report** → open the report → **Download PDF**.

Show the annotated image (green/red lines), the results table and the
calibration section.

### 8. Evaluation (30 s)

Open `docs/evaluation_results.md`.

> "On a synthetic benchmark of six parts at different scales, rotations and
> perspective tilts, the mean absolute error is about 0.4 mm and the mean
> absolute percentage error is about 1.1%. Repeatability over five noisy renders
> is under 0.02 mm."

## Likely questions

**Q: Why not measure any object?**
A: Planar parts let one calibrated top-down photo determine every dimension.
General 3D objects need multiple views or depth sensing, which is a different
project.

**Q: How do you know the scale?**
A: The ArUco marker has a known printed size. Its four corners give a
homography from photo pixels to millimetres; the rectified image is then
produced at a fixed 5 px/mm.

**Q: What is the accuracy?**
A: On synthetic tests, MAE ≈ 0.4 mm, MAPE ≈ 1.1%. With a phone camera on a real
part, expect roughly ±0.5–1 mm on a 200 mm part. That is why demo parts use
±1 mm or ±2 mm tolerances.

**Q: Why is extraction semi-automatic?**
A: Reading dimension text is reliable; understanding which feature each
dimension belongs to is a research problem. The system proposes and the user
confirms — that is honest and works on real drawings.

**Q: What happens if the photo is bad?**
A: The quality gate reports marker size, sharpness, a 0–100 score and warnings.
A photo without a marker is saved as failed with a clear message.

**Q: How is PASS/FAIL decided?**
A: `deviation = measured − nominal`; PASS when
`−tol_minus ≤ deviation ≤ tol_plus`. Accuracy % is
`100 × (1 − |deviation| / nominal)`.

**Q: Why SQLite?**
A: Single-user project, zero setup. Everything goes through SQLAlchemy, so
switching to PostgreSQL is a one-line change in `.env`.

**Q: What would you add next?**
A: OCR fallback for scanned drawings, multi-marker calibration for larger
parts, and a batch mode for multiple photos of the same part.
