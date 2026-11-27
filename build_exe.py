"""
build_exe.py
------------
Convenience script to compile the application into a Windows executable
using PyInstaller.

Run from the object_detector_app/ directory:
    python build_exe.py

Output lands in:
    dist/MicroIntegrated_ObjectDetector/   ← one-dir bundle
"""

import subprocess
import sys


def build() -> None:
    """Run PyInstaller with the required flags."""
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onedir",
        "--windowed",
        "--name", "MicroIntegrated_ObjectDetector",
        "--add-data", "assets;assets",
        "--add-data", "models;models",
        "app.py",
    ]

    print("Running PyInstaller…")
    print(" ".join(cmd))
    result = subprocess.run(cmd, check=False)

    if result.returncode == 0:
        print("\n✅ Build successful!")
        print("Executable is in: dist/MicroIntegrated_ObjectDetector/")
    else:
        print(f"\n❌ Build failed with exit code {result.returncode}")
        sys.exit(result.returncode)


if __name__ == "__main__":
    build()
