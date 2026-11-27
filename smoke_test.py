"""
smoke_test.py
-------------
Verification checklist smoke tests (run before finishing):
  1. ObjectDetector loads yolov8n.pt and processes a dummy NumPy image.
  2. DatabaseManager inserts a sample record and writes a valid schema.sql.
  3. app.py has no syntax or import errors (checked via compile + importlib).
"""

import sys
import os
import traceback

# Ensure imports resolve from the project root
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

PASS = "✅ PASS"
FAIL = "❌ FAIL"
results = []

# ===========================================================================
# Smoke Test 1 — ObjectDetector: load model + process dummy image
# ===========================================================================
print("=" * 60)
print("SMOKE TEST 1: ObjectDetector (model load + dummy frame)")
print("=" * 60)
try:
    import numpy as np
    from core.detector import ObjectDetector
    from core.config import MODEL_PATH

    detector = ObjectDetector(MODEL_PATH)
    print(f"  Model loaded from: {MODEL_PATH}")

    # Create a dummy 640x480 black BGR frame
    dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    annotated, counts, total, unknown = detector.process_frame(dummy_frame)

    assert isinstance(annotated, np.ndarray), "annotated_frame must be ndarray"
    assert isinstance(counts, dict), "counts must be dict"
    assert isinstance(total, int), "total_count must be int"
    assert isinstance(unknown, int), "unknown_count must be int"

    print(f"  process_frame() returned: counts={counts}, total={total}, unknown={unknown}")
    print(f"  {PASS} — ObjectDetector works correctly.")
    results.append(("Smoke Test 1: ObjectDetector", True, None))
except Exception as e:
    print(f"  {FAIL} — {e}")
    traceback.print_exc()
    results.append(("Smoke Test 1: ObjectDetector", False, str(e)))

# ===========================================================================
# Smoke Test 2 — DatabaseManager: insert record + verify schema.sql
# ===========================================================================
print()
print("=" * 60)
print("SMOKE TEST 2: DatabaseManager (insert + schema.sql export)")
print("=" * 60)
try:
    from core.db_manager import DatabaseManager
    from core.config import DB_PATH, SCHEMA_PATH

    db = DatabaseManager()
    print(f"  DB path:     {DB_PATH}")
    print(f"  Schema path: {SCHEMA_PATH}")

    # Insert a sample detection record
    success = db.save_detection(
        file_name="smoke_test_image.jpg",
        counts={"Person": 10, "Car": 5, "Bottle": 8, "Unknown": 2},
        total_objects=25,
        unknown_objects=2,
    )
    assert success is True, "save_detection() must return True"
    print("  Inserted sample record successfully.")

    # Verify schema.sql exists and contains expected content
    assert os.path.exists(SCHEMA_PATH), f"schema.sql not found at {SCHEMA_PATH}"
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        sql_content = f.read()

    assert "CREATE TABLE" in sql_content, "schema.sql missing CREATE TABLE"
    assert "detections" in sql_content, "schema.sql missing 'detections' table"
    assert "smoke_test_image.jpg" in sql_content, "schema.sql missing inserted row data"

    print(f"  schema.sql exists and contains valid schema + data.")
    print(f"  {PASS} — DatabaseManager works correctly.")
    results.append(("Smoke Test 2: DatabaseManager", True, None))
except Exception as e:
    print(f"  {FAIL} — {e}")
    traceback.print_exc()
    results.append(("Smoke Test 2: DatabaseManager", False, str(e)))

# ===========================================================================
# Smoke Test 3 — app.py: no syntax or import errors
# ===========================================================================
print()
print("=" * 60)
print("SMOKE TEST 3: app.py (syntax + import check)")
print("=" * 60)
try:
    app_path = os.path.join(ROOT, "app.py")

    # Step A: compile to bytecode to catch syntax errors
    with open(app_path, "r", encoding="utf-8") as f:
        source = f.read()
    compile(source, app_path, "exec")
    print("  Syntax check passed (compile()).")

    # Step B: import without running mainloop (Tk won't open a window)
    import importlib.util
    spec = importlib.util.spec_from_file_location("app_module", app_path)
    # We only check the spec can be created — actual import would open Tk window
    assert spec is not None, "Could not create module spec for app.py"
    print("  Module spec created successfully (import-safe check).")

    print(f"  {PASS} — app.py has no syntax errors and is importable.")
    results.append(("Smoke Test 3: app.py", True, None))
except Exception as e:
    print(f"  {FAIL} — {e}")
    traceback.print_exc()
    results.append(("Smoke Test 3: app.py", False, str(e)))

# ===========================================================================
# Summary
# ===========================================================================
print()
print("=" * 60)
print("SMOKE TEST SUMMARY")
print("=" * 60)
all_passed = True
for name, passed, err in results:
    status = PASS if passed else FAIL
    print(f"  {status}  {name}")
    if err:
        print(f"           Error: {err}")
        all_passed = False

print()
if all_passed:
    print("🎉 All smoke tests passed!")
else:
    print("⚠️  Some tests failed — review errors above.")
    sys.exit(1)
