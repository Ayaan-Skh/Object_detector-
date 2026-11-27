"""
core/detector.py
----------------
Unified YOLOv8 inference engine for both image and video pipelines.
Follows DRY principles: a single process_frame() method is shared between
detect_image() and detect_video() so bounding-box logic lives in one place.
"""

import threading
from typing import Callable

import cv2
import numpy as np
from ultralytics import YOLO

from core.config import CONF_KNOWN_THRESHOLD, CONF_UNKNOWN_THRESHOLD


class ObjectDetector:
    """
    Wraps a YOLOv8 model and exposes high-level detection methods.

    Usage
    -----
    detector = ObjectDetector(model_path="models/yolov8n.pt")
    annotated_img, counts, total, unknown = detector.detect_image("photo.jpg")
    """

    def __init__(self, model_path: str) -> None:
        """
        Load the YOLO model once at construction time.

        Args:
            model_path: Filesystem path to the YOLOv8 .pt weights file.

        Raises:
            RuntimeError: If the model file cannot be loaded.
        """
        try:
            self.model = YOLO(model_path)
        except Exception as exc:
            raise RuntimeError(f"Failed to load YOLO model from '{model_path}': {exc}") from exc

    # ------------------------------------------------------------------
    # Core shared inference method
    # ------------------------------------------------------------------

    def process_frame(
        self,
        frame: np.ndarray,
    ) -> tuple[np.ndarray, dict[str, int], int, int]:
        """
        Run YOLOv8 inference on a single BGR frame and annotate it.

        Detection thresholds
        --------------------
        * conf >= CONF_KNOWN_THRESHOLD  (0.50): class name label, green box.
        * CONF_UNKNOWN_THRESHOLD (0.15) <= conf < CONF_KNOWN_THRESHOLD: 
          'Unknown' label, orange box.
        * conf < CONF_UNKNOWN_THRESHOLD: ignored entirely.

        Args:
            frame: A BGR NumPy image array (as returned by cv2.imread /
                   cv2.VideoCapture.read).

        Returns:
            annotated_frame : BGR image with drawn bounding boxes & labels.
            counts          : Dict mapping class/\"Unknown\" → detection count.
            total_count     : Sum of all values in counts.
            unknown_count   : Number of low-confidence \"Unknown\" detections.
        """
        counts: dict[str, int] = {}
        unknown_count: int = 0

        # Run inference; use the low threshold so we can capture unknowns too
        results = self.model(frame, conf=CONF_UNKNOWN_THRESHOLD, verbose=False)

        annotated_frame = frame.copy()

        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue

            for box in boxes:
                confidence: float = float(box.conf[0])
                class_id: int = int(box.cls[0])
                class_name: str = self.model.names[class_id]

                # Bounding-box coordinates (integer pixel values)
                x1, y1, x2, y2 = map(int, box.xyxy[0])

                if confidence >= CONF_KNOWN_THRESHOLD:
                    # ---- Known object ----
                    label = f"{class_name} {confidence:.2f}"
                    color = (0, 200, 0)   # Green (BGR)
                    counts[class_name] = counts.get(class_name, 0) + 1
                else:
                    # ---- Unknown / low-confidence object ----
                    label = f"Unknown {confidence:.2f}"
                    color = (0, 165, 255)  # Orange (BGR)
                    counts["Unknown"] = counts.get("Unknown", 0) + 1
                    unknown_count += 1

                # Draw rectangle
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)

                # Draw label background for readability
                (text_w, text_h), baseline = cv2.getTextSize(
                    label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1
                )
                cv2.rectangle(
                    annotated_frame,
                    (x1, y1 - text_h - baseline - 4),
                    (x1 + text_w, y1),
                    color,
                    -1,
                )
                cv2.putText(
                    annotated_frame,
                    label,
                    (x1, y1 - baseline - 2),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),  # White text
                    1,
                    cv2.LINE_AA,
                )

        total_count: int = sum(counts.values())
        return annotated_frame, counts, total_count, unknown_count

    # ------------------------------------------------------------------
    # Image detection
    # ------------------------------------------------------------------

    def detect_image(
        self,
        image_path: str,
    ) -> tuple[np.ndarray, dict[str, int], int, int]:
        """
        Detect objects in a still image file.

        Args:
            image_path: Absolute or relative path to the image file.

        Returns:
            annotated_rgb: RGB NumPy image (ready for Pillow / CTk display).
            counts       : Per-class detection counts.
            total_count  : Total objects detected.
            unknown_count: Count of low-confidence unknown objects.

        Raises:
            FileNotFoundError: If the image cannot be read by OpenCV.
        """
        bgr_frame = cv2.imread(image_path)
        if bgr_frame is None:
            raise FileNotFoundError(f"Cannot read image: '{image_path}'")

        annotated_bgr, counts, total_count, unknown_count = self.process_frame(bgr_frame)

        # Convert BGR → RGB for display in Pillow / CustomTkinter
        annotated_rgb = cv2.cvtColor(annotated_bgr, cv2.COLOR_BGR2RGB)
        return annotated_rgb, counts, total_count, unknown_count

    # ------------------------------------------------------------------
    # Video detection
    # ------------------------------------------------------------------

    def detect_video(
        self,
        video_path: str,
        frame_callback: Callable[[np.ndarray], None],
        stop_event: threading.Event,
    ) -> tuple[dict[str, int], int, int]:
        """
        Detect objects across all frames of a video file.

        Runs until the video ends or stop_event is set (allowing the GUI to
        cancel processing). Each annotated RGB frame is sent to frame_callback
        so the GUI can update in real-time without blocking.

        Aggregation strategy: cumulative per-class totals across all frames so
        the final summary reflects how many object-detections occurred overall.
        Unknown objects are similarly aggregated.

        Args:
            video_path     : Path to the video file.
            frame_callback : Callable that accepts an RGB NumPy array; called
                             after every processed frame.
            stop_event     : threading.Event; detection stops when set.

        Returns:
            final_counts   : Cumulative per-class detection counts.
            total_count    : Total detections across all frames.
            unknown_count  : Total unknown detections across all frames.

        Raises:
            FileNotFoundError: If OpenCV cannot open the video.
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise FileNotFoundError(f"Cannot open video: '{video_path}'")

        final_counts: dict[str, int] = {}
        total_count: int = 0
        unknown_count: int = 0

        try:
            while not stop_event.is_set():
                ret, frame = cap.read()
                if not ret:
                    break  # End of video

                annotated_bgr, frame_counts, frame_total, frame_unknown = self.process_frame(frame)

                # Accumulate statistics
                for cls, cnt in frame_counts.items():
                    final_counts[cls] = final_counts.get(cls, 0) + cnt
                total_count += frame_total
                unknown_count += frame_unknown

                # Send RGB frame to GUI callback
                annotated_rgb = cv2.cvtColor(annotated_bgr, cv2.COLOR_BGR2RGB)
                frame_callback(annotated_rgb)
        finally:
            cap.release()

        return final_counts, total_count, unknown_count
