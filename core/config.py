"""
core/config.py
--------------
Centralized configuration: paths, thresholds, and constants.
Provides a PyInstaller-safe resource_path() helper so that asset and model
paths resolve correctly both in development (plain Python) and when bundled
inside a one-dir PyInstaller .exe (_MEIPASS).
"""

import os
import sys


def resource_path(relative_path: str) -> str:
    """
    Return the absolute path to a bundled resource.

    When running as a PyInstaller bundle, temporary files are extracted to
    sys._MEIPASS. In development, we resolve relative to the directory that
    contains this config.py file (i.e. the project root's core/ parent).

    Args:
        relative_path: Path relative to the project root (e.g. "models/yolov8n.pt").

    Returns:
        Absolute filesystem path as a string.
    """
    if hasattr(sys, "_MEIPASS"):
        # PyInstaller bundles files into a temp folder stored in _MEIPASS
        base_path = sys._MEIPASS
    else:
        # Development: go up one level from core/ to reach the project root
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    return os.path.join(base_path, relative_path)


# ---------------------------------------------------------------------------
# Application metadata
# ---------------------------------------------------------------------------
APP_TITLE: str = "AI Object Detection - Micro Integrated Semiconductor Systems Pvt. Ltd."
COMPANY_NAME: str = "Micro Integrated Semiconductor Systems Pvt. Ltd."

# ---------------------------------------------------------------------------
# Asset & model paths  (resolved via resource_path for PyInstaller safety)
# ---------------------------------------------------------------------------
MODEL_PATH: str = resource_path("models/yolov8n.pt")
LOGO_PATH: str = resource_path("assets/logo.png")

# ---------------------------------------------------------------------------
# Database paths  (kept outside _MEIPASS so writes persist on disk)
# DB_PATH is intentionally relative to the working directory, not _MEIPASS.
# ---------------------------------------------------------------------------
DB_PATH: str = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "database",
    "detections.db",
)
SCHEMA_PATH: str = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "database",
    "schema.sql",
)

# ---------------------------------------------------------------------------
# Detection confidence thresholds
# ---------------------------------------------------------------------------
CONF_KNOWN_THRESHOLD: float = 0.50    # Above this → labelled with class name (green)
CONF_UNKNOWN_THRESHOLD: float = 0.15  # Between this and KNOWN → "Unknown" (orange)
