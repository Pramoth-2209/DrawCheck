# DrawCheck — User Manual

## 1. Starting the app

```powershell
.\dev.ps1
```

This opens two windows: the API on http://127.0.0.1:8000 (docs at `/docs`) and
the UI on http://localhost:5173.

To start them manually:

```powershell
cd backend
.\myenv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

cd frontend
npm run dev
```

## 2. Upload a drawing

1. Open **Drawings** → **Upload drawing**.
2. Choose a JPG, PNG or PDF (max 20 MB). PDFs are rasterized at 300 DPI.
3. Open the drawing to see its preview and metadata.

## 3. Get the dimensions

Two ways, both available on the drawing page:

- **Extract from drawing** — for PDFs with a text layer, DrawCheck reads the
  dimension callouts (`120 ±0.5`, `Ø25`, `2x Ø6`, `R10`, `45°`, …) and shows
  them as proposals. Tick the ones you want and click **Add selected**.
- **Add dimension** — enter a dimension manually: label, kind, nominal value,
  tolerance + and −, unit.

Tolerances are positive magnitudes: the acceptable range is
`nominal − tol_minus` to `nominal + tol_plus`. A symmetric `±0.5` is
`Tolerance + = 0.5`, `Tolerance − = 0.5`.

## 4. Prepare the calibration marker

1. On the drawing page, click **Marker PDF** (in the *Capture & calibrate* card).
2. Print it at **100% scale** — turn off "fit to page".
3. Measure the printed black square with a ruler. It should be **50 mm** per
   side. If your printer scaled it, enter the measured size when uploading.

## 5. Photograph the finished part

- Place the marker **flat on the same plane** as the part, fully visible.
- Photograph from directly above, in even light, with the whole part and marker
  in frame and in focus.
- Avoid shadows across the part and glare on the marker.

## 6. Upload and calibrate

1. On the drawing page, click **Upload photo**.
2. Choose the photo and enter the printed marker size in millimetres (default 50).
3. Click **Calibrate photo**.

DrawCheck detects the marker, computes the perspective transform and produces a
top-down rectified image at 5 px/mm. If no marker is found, the capture is saved
as *Failed* with an explanation.

Open the capture to see the original photo, the rectified view, and the
calibration metrics: quality score, photo scale, rectified scale, marker size in
pixels, sharpness and any warnings.

## 7. Measure

On the capture page, in **Measure & compare**:

### Automatic detection

Click **Detect features**. DrawCheck finds the outer outline (length and width)
and circular holes (diameter). Results appear on the image in blue and in the
measurement list.

### Manual point picking

1. Choose the dimension you want to measure in **Measure against** (or
   *Free measurement*).
2. Click points on the rectified image:
   - 2 points for linear, diameter, radius or position measurements;
   - 3 points for an angle (first arm, vertex, second arm).
3. Check the live value preview, then click **Save measurement**.

### Linking

Each measurement has a dropdown to link it to a dimension. Linked measurements
turn green on the image. Auto-detected features start unlinked — link the ones
that correspond to your drawing dimensions.

## 8. Read the results

The **Accuracy results** card shows:

- summary tiles: passed, failed, unmeasured, pass rate, overall accuracy, max
  deviation;
- a table per dimension: nominal, tolerance, measured, deviation, accuracy %,
  and **PASS / FAIL / Unmeasured**.

A dimension is **PASS** when `−tol_minus ≤ measured − nominal ≤ tol_plus`.

## 9. Generate the report

In the **Accuracy report** card, click **Generate report**. A report is saved
with:

- an annotated capture (green = PASS, red = FAIL, blue = unlinked);
- the results table and summary;
- the calibration details;
- a downloadable **PDF** and **JSON** export.

Reports are snapshots: changing measurements later does not alter an existing
report — generate a new one instead.

## 10. Tips and troubleshooting

| Problem | What to do |
|---|---|
| "No ArUco marker detected" | Make sure the marker is fully in frame, flat, in focus and not in shadow. Print at 100% scale. |
| Low quality score / "marker is small" | Move the camera closer or print a larger marker. |
| "Photo looks blurry" | Hold the camera steady, tap to focus, use more light. |
| Detection finds the wrong outline | Use manual point picking instead, or improve contrast between the part and the background. |
| Dimensions look wrong | Check the marker size you entered matches the printed marker. |
| Backend logs "Database schema is out of date" | Delete `backend/app.db` and `backend/storage/*`, then restart the backend. |
