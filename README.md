# AI Object Detection Desktop Application
**Micro Integrated Semiconductor Systems Pvt. Ltd.**

---

## 1. Project Overview & Architecture

A fully self-contained Windows desktop application that performs **local AI object detection** on images and videos using the YOLOv8n model. All inference, storage, and display run on the user's machine — no internet connection is required at runtime.

```
object_detector_app/
├── assets/           logo.png (company branding)
├── models/           yolov8n.pt (YOLOv8 nano weights)
├── database/         detections.db + schema.sql
├── core/
│   ├── config.py     Centralised paths & thresholds
│   ├── detector.py   YOLOv8 inference engine
│   └── db_manager.py SQLite CRUD layer
├── app.py            CustomTkinter GUI
├── build_exe.py      PyInstaller build helper
├── installer.iss     Inno Setup installer script
└── requirements.txt  Python dependencies
```

**Module responsibilities (strictly separated):**

| Module | Responsibility |
|---|---|
| `core/config.py` | All constants, paths, thresholds |
| `core/detector.py` | AI inference only (no UI, no DB) |
| `core/db_manager.py` | SQLite only (no UI, no inference) |
| `app.py` | UI only (delegates to core modules) |

---

## 2. Local Setup & Installation

### Prerequisites
- Python 3.10 or later
- Windows 10 / 11 (64-bit)

### Steps

```bash
# 1. Clone / extract the project
cd object_detector_app

# 2. (Recommended) Create a virtual environment
python -m venv .venv
.venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Download model weights (once — requires internet)
python - <<'EOF'
from ultralytics import YOLO
import shutil, os
m = YOLO("yolov8n.pt")
os.makedirs("models", exist_ok=True)
shutil.copy("yolov8n.pt", "models/yolov8n.pt")
EOF

# 5. Run the application
python app.py
```

> **Logo placement:** Drop the official `logo.png` (200×60 px recommended) into `assets/logo.png`. A generated placeholder is used automatically if the file is absent.

---

## 3. AI Model Details

| Property | Value |
|---|---|
| Model | YOLOv8n (nano) |
| Weight file | `models/yolov8n.pt` |
| Known-object threshold | ≥ 0.50 confidence (green box) |
| Unknown-object threshold | 0.15 – 0.49 confidence (orange box) |
| Below threshold | < 0.15 — ignored entirely |
| Classes | 80 COCO classes (person, car, bottle, …) |

**How detection works:**  
`detector.process_frame()` is the single shared method used by both image and video pipelines (DRY). It runs YOLOv8 inference at `conf=0.15`, then applies thresholds per box — no duplicated logic.

**Swapping in custom weights:**  
When a company-specific fine-tuned model is available, replace `models/yolov8n.pt` with the new `.pt` file and update `MODEL_PATH` in `core/config.py` if the filename differs. No other changes are needed.

---

## 4. Database Schema & `.sql` File

### Schema

```sql
CREATE TABLE IF NOT EXISTS detections (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name       TEXT    NOT NULL,   -- e.g. "photo.jpg"
    detected_at     TEXT    NOT NULL,   -- "YYYY-MM-DD HH:MM:SS"
    object_names    TEXT    NOT NULL,   -- "Person, Car, Unknown"
    object_counts   TEXT    NOT NULL,   -- '{"Person": 10, "Car": 5}'
    total_objects   INTEGER NOT NULL,
    unknown_objects INTEGER NOT NULL
);
```

### `database/schema.sql`

This file is **auto-generated and auto-updated** by `DatabaseManager`:
- Created on first run via `conn.iterdump()`.
- Regenerated after every `save_detection()` call.
- Always contains both the schema **and** all current data rows — making it a complete, replayable SQLite dump you can submit as-is.

---

## 5. User Guide

### Running the App
```bash
python app.py
```

### Workflow
1. Click **📷 Upload Image** or **🎬 Upload Video** to load a file.
2. Click **🔍 Detect** — the model runs and annotated output appears in the display area.
3. Click **📊 Output** to see the per-class breakdown:
   ```
   Person: 10
   Car: 5
   Bottle: 8
   Unknown: 2

   Total: 25
   ```
4. Click **💾 Send to Server** to persist results to the local SQLite database.

---

## 6. EXE Build Instructions

### Step 1 — Build the executable
```bash
python build_exe.py
```
Output: `dist/MicroIntegrated_ObjectDetector/`

### Step 2 — Build the installer (optional)
1. Install [Inno Setup](https://jrsoftware.org/isinfo.php) on your machine.
2. Open `installer.iss` in the Inno Setup IDE **or** run:
   ```bash
   ISCC.exe installer.iss
   ```
3. Output installer: `installer_output/MicroIntegrated_ObjectDetector_Setup.exe`

---

## 7. Submission Checklist

| Artifact | Location |
|---|---|
| Source code | `object_detector_app/` |
| EXE | `dist/MicroIntegrated_ObjectDetector/` |
| Installer script | `installer.iss` |
| Model weights | `models/yolov8n.pt` |
| SQL schema dump | `database/schema.sql` |
| Dependencies | `requirements.txt` |
| Documentation | `README.md` |
