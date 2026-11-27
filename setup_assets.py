"""
setup_assets.py
---------------
One-time setup script:
  1. Attempts to fetch the official company logo from microintegrated.in.
  2. Falls back to a programmatically generated Pillow banner if unreachable.
  3. Downloads yolov8n.pt via Ultralytics and saves it to models/yolov8n.pt.

Run from the object_detector_app/ directory:
    python setup_assets.py
"""

import os
import shutil
import sys

# ---------------------------------------------------------------------------
# 1. Company Logo
# ---------------------------------------------------------------------------

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)
LOGO_PATH = os.path.join(ASSETS_DIR, "logo.png")


def fetch_logo() -> bool:
    """
    Try to scrape an img tag containing 'logo' from microintegrated.in.
    Returns True if the logo was saved, False otherwise.
    """
    try:
        import re
        import urllib.request

        import requests

        print("Attempting to fetch logo from https://www.microintegrated.in …")
        resp = requests.get("https://www.microintegrated.in", timeout=8)
        resp.raise_for_status()

        # Find src of <img> tags whose src/alt/class contains 'logo'
        matches = re.findall(
            r'<img[^>]+(?:logo)[^>]+src=["\']([^"\']+)["\']'
            r'|<img[^>]+src=["\']([^"\']+)["\'][^>]+(?:logo)',
            resp.text,
            re.IGNORECASE,
        )
        img_url = None
        for m in matches:
            img_url = m[0] or m[1]
            if img_url:
                break

        if not img_url:
            print("  No logo img tag found.")
            return False

        # Make URL absolute if relative
        if img_url.startswith("/"):
            img_url = "https://www.microintegrated.in" + img_url

        print(f"  Found logo URL: {img_url}")
        urllib.request.urlretrieve(img_url, LOGO_PATH)
        print(f"  ✅ Logo saved to {LOGO_PATH}")
        return True

    except Exception as exc:
        print(f"  Logo fetch failed: {exc}")
        return False


def generate_placeholder_logo() -> None:
    """Generate a 200×60 PNG banner using Pillow as a fallback logo."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGBA", (200, 60), color=(30, 60, 120, 255))
    draw = ImageDraw.Draw(img)

    # Try to use a system font; fall back to default if unavailable
    try:
        font = ImageFont.truetype("arial.ttf", 13)
    except OSError:
        font = ImageFont.load_default()

    text = "MICRO INTEGRATED"
    # Center text
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = (200 - text_w) // 2
    y = (60 - text_h) // 2
    draw.text((x, y), text, fill=(255, 255, 255, 255), font=font)

    img.save(LOGO_PATH)
    print(f"  ✅ Placeholder logo generated at {LOGO_PATH}")


print("=" * 60)
print("STEP 1: Company Logo")
print("=" * 60)
if not os.path.exists(LOGO_PATH):
    if not fetch_logo():
        print("  Generating Pillow placeholder logo…")
        generate_placeholder_logo()
else:
    print(f"  Logo already exists at {LOGO_PATH}, skipping.")

# ---------------------------------------------------------------------------
# 2. YOLOv8n model weights
# ---------------------------------------------------------------------------

MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
os.makedirs(MODELS_DIR, exist_ok=True)
MODEL_DST = os.path.join(MODELS_DIR, "yolov8n.pt")

print()
print("=" * 60)
print("STEP 2: YOLOv8n Model Weights")
print("=" * 60)

if not os.path.exists(MODEL_DST):
    print("  Downloading yolov8n.pt via Ultralytics…")
    try:
        from ultralytics import YOLO

        # Triggering YOLO("yolov8n.pt") downloads weights to the cache;
        # the .pt file is then copied to models/
        model = YOLO("yolov8n.pt")

        # Ultralytics may save the file in the current directory or its cache
        local_pt = "yolov8n.pt"
        if os.path.exists(local_pt):
            shutil.copy(local_pt, MODEL_DST)
            print(f"  ✅ Copied {local_pt} → {MODEL_DST}")
        else:
            # Try the ultralytics hub cache path
            import torch
            cache_dir = os.path.join(torch.hub.get_dir(), "ultralytics", "assets")
            cached = os.path.join(cache_dir, "yolov8n.pt")
            if os.path.exists(cached):
                shutil.copy(cached, MODEL_DST)
                print(f"  ✅ Copied from cache → {MODEL_DST}")
            else:
                # Last resort: ask ultralytics for the model's loaded path
                src = str(model.ckpt_path)
                if os.path.exists(src):
                    shutil.copy(src, MODEL_DST)
                    print(f"  ✅ Copied {src} → {MODEL_DST}")
                else:
                    print(f"  ⚠️  Could not locate yolov8n.pt; place it manually in {MODEL_DST}")
    except Exception as exc:
        print(f"  ❌ Model download failed: {exc}")
        sys.exit(1)
else:
    print(f"  Model already exists at {MODEL_DST}, skipping.")

print()
print("✅ Asset setup complete.")
