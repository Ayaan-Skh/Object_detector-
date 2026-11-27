# Fix Tcl/Tk path resolution for Python 3.13 on Windows.
# Must be set BEFORE tkinter or customtkinter is imported.
import os as _os, sys as _sys

def _fix_tcl_path():
    """Set TCL_LIBRARY / TK_LIBRARY so tkinter finds init.tcl inside a venv."""
    if _sys.platform != "win32":
        return
    # Only apply when the env vars are missing or wrong
    if _os.environ.get("TCL_LIBRARY") and _os.path.isdir(_os.environ["TCL_LIBRARY"]):
        return
    # Walk up from the venv python.exe to locate the base Python installation
    python_exe = _sys.executable  # e.g. ...\.venv\Scripts\python.exe
    # Resolve the base interpreter (follow the venv link)
    base = _sys.base_prefix        # Points to the real Python install root
    tcl_dir = _os.path.join(base, "tcl")
    if not _os.path.isdir(tcl_dir):
        return
    for name in _os.listdir(tcl_dir):
        full = _os.path.join(tcl_dir, name)
        if not _os.path.isdir(full):
            continue  # skip .lib files and other non-directories
        if name.startswith("tcl8"):
            _os.environ["TCL_LIBRARY"] = full
        if name.startswith("tk8"):
            _os.environ["TK_LIBRARY"] = full

_fix_tcl_path()

# ---------------------------------------------------------------------------
# Module docstring (after Tcl fix so it doesn't confuse linters)
# ---------------------------------------------------------------------------
# CustomTkinter desktop GUI for the AI Object Detection application.
# Strictly separated from ML inference (core/detector.py) and database
# logic (core/db_manager.py); this module handles only UI concerns.
#
# Layout:
#   ┌──────────────────────────────────────────────────────────────────┐
#   │  [Logo]   Micro Integrated Semiconductor Systems Pvt. Ltd.       │  ← Header
#   ├─────────────┬────────────────────────────────────────────────────┤
#   │ Upload Image│                                                     │
#   │ Upload Video│          Main Display Canvas                        │  ← Body
#   │ Detect      │       (preview / annotated output)                  │
#   │ Output      │                                                     │
#   │ Send to DB  │                                                     │
#   ├─────────────┴────────────────────────────────────────────────────┤
#   │  Status bar                                                       │  ← Footer
#   └──────────────────────────────────────────────────────────────────┘

import os
import threading
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageTk

from core.config import APP_TITLE, COMPANY_NAME, LOGO_PATH, MODEL_PATH
from core.db_manager import DatabaseManager
from core.detector import ObjectDetector

# ---------------------------------------------------------------------------
# Global appearance
# ---------------------------------------------------------------------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()

        self.title(APP_TITLE)
        self.geometry("1100x700")
        self.minsize(900, 600)

        # ---- State ----
        self._media_path: str = ""         # Currently loaded file path
        self._media_type: str = ""         # "image" or "video"
        self._current_counts: dict[str, int] = {}
        self._current_total: int = 0
        self._current_unknown: int = 0
        self._stop_event = threading.Event()
        self._display_image: ImageTk.PhotoImage | None = None  # Keep reference alive

        # ---- Core services (lazy-load detector on first Detect click) ----
        self._detector: ObjectDetector | None = None
        self._db = DatabaseManager()

        self._build_ui()
        self._set_status("Ready  |  YOLOv8n Local Model Ready")

    # ======================================================================
    # UI Construction
    # ======================================================================

    def _build_ui(self) -> None:
        """Construct all widgets."""
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_sidebar()
        self._build_display()
        self._build_statusbar()

    # ------------------------------------------------------------------
    # Header
    # ------------------------------------------------------------------

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, corner_radius=0, height=70)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        # Company logo
        try:
            logo_img = Image.open(LOGO_PATH).resize((180, 54), Image.LANCZOS)
            logo_ctk = ctk.CTkImage(light_image=logo_img, dark_image=logo_img, size=(180, 54))
            logo_label = ctk.CTkLabel(header, image=logo_ctk, text="")
            logo_label.grid(row=0, column=0, padx=(16, 8), pady=8)
        except Exception:
            # Fallback text if logo file is missing
            logo_label = ctk.CTkLabel(header, text="[Logo]", font=("Arial", 12))
            logo_label.grid(row=0, column=0, padx=(16, 8), pady=8)

        # Company name
        title_label = ctk.CTkLabel(
            header,
            text=COMPANY_NAME,
            font=ctk.CTkFont(family="Arial", size=16, weight="bold"),
        )
        title_label.grid(row=0, column=1, padx=8, pady=8, sticky="w")

    # ------------------------------------------------------------------
    # Left sidebar — controls
    # ------------------------------------------------------------------

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=180, corner_radius=0)
        sidebar.grid(row=1, column=0, sticky="ns")
        sidebar.grid_rowconfigure(10, weight=1)

        btn_cfg = {"width": 150, "corner_radius": 8, "font": ctk.CTkFont(size=13)}

        ctk.CTkLabel(
            sidebar,
            text="Controls",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, padx=15, pady=(20, 10))

        self._btn_upload_img = ctk.CTkButton(
            sidebar, text="📷  Upload Image", command=self._upload_image, **btn_cfg
        )
        self._btn_upload_img.grid(row=1, column=0, padx=15, pady=6)

        self._btn_upload_vid = ctk.CTkButton(
            sidebar, text="🎬  Upload Video", command=self._upload_video, **btn_cfg
        )
        self._btn_upload_vid.grid(row=2, column=0, padx=15, pady=6)

        self._btn_detect = ctk.CTkButton(
            sidebar,
            text="🔍  Detect",
            command=self._run_detection,
            fg_color="#1f6aa5",
            **btn_cfg,
        )
        self._btn_detect.grid(row=3, column=0, padx=15, pady=6)

        self._btn_output = ctk.CTkButton(
            sidebar, text="📊  Output", command=self._show_output, **btn_cfg
        )
        self._btn_output.grid(row=4, column=0, padx=15, pady=6)

        self._btn_send = ctk.CTkButton(
            sidebar,
            text="💾  Send to Server",
            command=self._send_to_db,
            fg_color="#2d7a3a",
            **btn_cfg,
        )
        self._btn_send.grid(row=5, column=0, padx=15, pady=6)

    # ------------------------------------------------------------------
    # Main display canvas
    # ------------------------------------------------------------------

    def _build_display(self) -> None:
        display_frame = ctk.CTkFrame(self, corner_radius=8, border_width=2, border_color="#3a3a4a")
        display_frame.grid(row=1, column=1, padx=12, pady=12, sticky="nsew")
        display_frame.grid_rowconfigure(0, weight=1)
        display_frame.grid_columnconfigure(0, weight=1)

        self._canvas_label = ctk.CTkLabel(
            display_frame,
            text="Upload an image or video to begin detection.",
            font=ctk.CTkFont(size=14),
            text_color="gray",
        )
        self._canvas_label.grid(row=0, column=0, sticky="nsew")

    # ------------------------------------------------------------------
    # Status bar
    # ------------------------------------------------------------------

    def _build_statusbar(self) -> None:
        self._status_var = ctk.StringVar(value="")
        status_bar = ctk.CTkLabel(
            self,
            textvariable=self._status_var,
            anchor="w",
            font=ctk.CTkFont(size=11),
            fg_color=("gray85", "gray20"),
            corner_radius=0,
        )
        status_bar.grid(row=2, column=0, columnspan=2, sticky="ew", ipady=4, padx=0)

    # ======================================================================
    # Event Handlers
    # ======================================================================

    def _upload_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Image",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp"), ("All files", "*.*")],
        )
        if not path:
            return
        self._media_path = path
        self._media_type = "image"
        self._current_counts = {}
        self._current_total = 0
        self._current_unknown = 0
        self._show_preview(path)
        self._set_status(f"Image loaded: {os.path.basename(path)}  |  YOLOv8n Local Model Ready")

    def _upload_video(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Video",
            filetypes=[("Video files", "*.mp4 *.avi *.mov *.mkv"), ("All files", "*.*")],
        )
        if not path:
            return
        self._media_path = path
        self._media_type = "video"
        self._current_counts = {}
        self._current_total = 0
        self._current_unknown = 0
        self._set_status(f"Video loaded: {os.path.basename(path)}  |  YOLOv8n Local Model Ready")
        self._canvas_label.configure(
            text=f"Video ready: {os.path.basename(path)}\nPress Detect to start processing.",
            image=None,
        )

    def _run_detection(self) -> None:
        if not self._media_path:
            messagebox.showwarning("No File", "Please upload an image or video first.")
            return

        # Lazy-load the detector (downloads/reads model only once)
        if self._detector is None:
            self._set_status("Loading YOLOv8n model…")
            self.update_idletasks()
            try:
                self._detector = ObjectDetector(MODEL_PATH)
            except RuntimeError as exc:
                messagebox.showerror("Model Error", str(exc))
                self._set_status("Error loading model.")
                return

        if self._media_type == "image":
            self._detect_image()
        elif self._media_type == "video":
            self._detect_video_threaded()

    def _detect_image(self) -> None:
        """Run image detection synchronously (fast enough for single frames)."""
        self._set_status("Processing image…")
        self.update_idletasks()
        try:
            annotated_rgb, counts, total, unknown = self._detector.detect_image(self._media_path)
            self._current_counts = counts
            self._current_total = total
            self._current_unknown = unknown
            self._display_rgb_image(annotated_rgb)
            self._set_status(
                f"Done  |  File: {os.path.basename(self._media_path)}"
                f"  |  Total: {total}  |  Unknown: {unknown}"
                f"  |  YOLOv8n Local Model Ready"
            )
        except FileNotFoundError as exc:
            messagebox.showerror("File Error", str(exc))
            self._set_status("Error reading file.")
        except Exception as exc:
            messagebox.showerror("Detection Error", f"An error occurred:\n{exc}")
            self._set_status("Detection error.")

    def _detect_video_threaded(self) -> None:
        """Run video detection in a background daemon thread so the UI stays responsive."""
        self._stop_event.clear()
        self._set_buttons_enabled(False)
        self._set_status(f"Processing video: {os.path.basename(self._media_path)}  |  Press close to cancel")

        def _worker() -> None:
            try:
                counts, total, unknown = self._detector.detect_video(
                    self._media_path,
                    frame_callback=self._on_video_frame,
                    stop_event=self._stop_event,
                )
                self._current_counts = counts
                self._current_total = total
                self._current_unknown = unknown
                self.after(0, self._on_video_done)
            except FileNotFoundError as exc:
                self.after(0, lambda: messagebox.showerror("File Error", str(exc)))
            except Exception as exc:
                self.after(0, lambda: messagebox.showerror("Detection Error", f"An error occurred:\n{exc}"))
            finally:
                self.after(0, lambda: self._set_buttons_enabled(True))

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()

    def _on_video_frame(self, rgb_frame) -> None:
        """Called from the worker thread for each processed video frame."""
        self.after(0, lambda: self._display_rgb_image(rgb_frame))

    def _on_video_done(self) -> None:
        self._set_status(
            f"Video done  |  File: {os.path.basename(self._media_path)}"
            f"  |  Total: {self._current_total}  |  Unknown: {self._current_unknown}"
            f"  |  YOLOv8n Local Model Ready"
        )

    def _show_output(self) -> None:
        """Display a summary modal with per-class object counts."""
        if not self._current_counts and self._current_total == 0:
            messagebox.showinfo("Output", "No detection results yet. Run detection first.")
            return

        win = ctk.CTkToplevel(self)
        win.title("Detection Output")
        win.geometry("360x420")
        win.resizable(False, False)
        win.grab_set()

        ctk.CTkLabel(
            win,
            text="Detection Results",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(pady=(20, 10))

        lines = []
        for cls, cnt in self._current_counts.items():
            lines.append(f"{cls}: {cnt}")
        lines.append(f"\nTotal: {self._current_total}")

        result_text = "\n".join(lines)
        ctk.CTkLabel(
            win,
            text=result_text,
            font=ctk.CTkFont(family="Courier New", size=13),
            justify="left",
        ).pack(padx=30, pady=10, anchor="w")

        ctk.CTkButton(win, text="Close", command=win.destroy, width=120).pack(pady=20)

    def _send_to_db(self) -> None:
        """Save current detection results to the local SQLite database."""
        if not self._current_counts and self._current_total == 0:
            messagebox.showwarning("No Results", "No detection results to save. Run detection first.")
            return

        file_name = os.path.basename(self._media_path) if self._media_path else "unknown"
        success = self._db.save_detection(
            file_name=file_name,
            counts=self._current_counts,
            total_objects=self._current_total,
            unknown_objects=self._current_unknown,
        )
        if success:
            messagebox.showinfo("Saved", "Results saved to local database successfully!")
        else:
            messagebox.showerror("Error", "Failed to save results to the database.")

    # ======================================================================
    # UI Helpers
    # ======================================================================

    def _show_preview(self, image_path: str) -> None:
        """Load and display an image preview on the canvas label."""
        try:
            img = Image.open(image_path)
            self._display_pil_image(img)
        except Exception as exc:
            messagebox.showerror("Preview Error", f"Cannot open image for preview:\n{exc}")

    def _display_rgb_image(self, rgb_array) -> None:
        """Display a NumPy RGB array on the canvas label."""
        from PIL import Image as PILImage
        img = PILImage.fromarray(rgb_array)
        self._display_pil_image(img)

    def _display_pil_image(self, img: Image.Image) -> None:
        """Resize a PIL image to fit the canvas label and display it."""
        label = self._canvas_label
        label.update_idletasks()
        w = label.winfo_width() or 800
        h = label.winfo_height() or 540
        img.thumbnail((w, h), Image.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(img.width, img.height))
        label.configure(image=ctk_img, text="")
        label._image = ctk_img  # Prevent GC

    def _set_status(self, text: str) -> None:
        self._status_var.set(f"  {text}")

    def _set_buttons_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for btn in (self._btn_upload_img, self._btn_upload_vid, self._btn_detect,
                    self._btn_output, self._btn_send):
            btn.configure(state=state)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = App()
    app.mainloop()
