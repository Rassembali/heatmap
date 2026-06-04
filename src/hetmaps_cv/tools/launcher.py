#!/usr/bin/env python3
"""
Hetmaps Launcher — the entry-point window shown before calibration or live-overlay.

This version uses a unified single-window interface with a QStackedWidget to 
switch between the Home Launcher, Calibration Editor, and Live Overlay Player.
"""

from __future__ import annotations

import sys
import cv2
import numpy as np
from pathlib import Path
from typing import Optional

from hetmaps_cv.paths import (
    DEFAULT_CALIBRATION_PATH,
    DEFAULT_FLOOR_PLAN_PATH,
    DEFAULT_LIVE_OUTPUT_DIR,
    DEFAULT_MODEL_PATH,
)

try:
    from PySide6.QtCore import Qt, Signal, Slot
    from PySide6.QtGui import QColor, QFont, QImage, QPixmap
    from PySide6.QtWidgets import (
        QApplication,
        QFileDialog,
        QFrame,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMainWindow,
        QPushButton,
        QSizePolicy,
        QSpacerItem,
        QStatusBar,
        QVBoxLayout,
        QWidget,
        QMessageBox,
        QGroupBox,
        QStackedWidget,
    )
except ImportError as exc:
    raise ImportError(
        "PySide6 is required. Install it with: python -m pip install PySide6"
    ) from exc


# ─────────────────────────────────────────────────────────────────────────────
# Stylesheet
# ─────────────────────────────────────────────────────────────────────────────

_DARK_STYLE = """
/* ── Window & backgrounds ── */
QMainWindow, QWidget#root_widget {
    background-color: #0d1117;
}
QGroupBox {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    margin-top: 14px;
    padding: 14px 12px 10px 12px;
    color: #c9d1d9;
    font-size: 13px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    color: #58a6ff;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
}

/* ── Labels ── */
QLabel {
    color: #8b949e;
    font-size: 12px;
}
QLabel#title_label {
    color: #ffffff;
    font-size: 26px;
    font-weight: 800;
    letter-spacing: -0.5px;
}
QLabel#subtitle_label {
    color: #58a6ff;
    font-size: 13px;
    font-weight: 500;
}
QLabel#section_label {
    color: #c9d1d9;
    font-size: 12px;
    font-weight: 600;
}

/* ── Line edits ── */
QLineEdit {
    background-color: #0d1117;
    border: 1px solid #30363d;
    border-radius: 6px;
    color: #c9d1d9;
    font-size: 12px;
    padding: 6px 10px;
    selection-background-color: #264f78;
}
QLineEdit:focus {
    border-color: #58a6ff;
}
QLineEdit::placeholder {
    color: #484f58;
}

/* ── Generic buttons ── */
QPushButton {
    background-color: #21262d;
    border: 1px solid #30363d;
    border-radius: 6px;
    color: #c9d1d9;
    font-size: 12px;
    font-weight: 600;
    padding: 6px 14px;
}
QPushButton:hover {
    background-color: #30363d;
    border-color: #8b949e;
    color: #f0f6fc;
}
QPushButton:pressed {
    background-color: #161b22;
}

/* ── Browse buttons ── */
QPushButton#browse_btn {
    background-color: #21262d;
    border-color: #30363d;
    color: #8b949e;
    font-size: 11px;
    padding: 5px 10px;
    min-width: 70px;
}
QPushButton#browse_btn:hover {
    border-color: #58a6ff;
    color: #58a6ff;
}

/* ── Primary action (Calibrate) ── */
QPushButton#btn_calibrate {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #1f6feb, stop:1 #388bfd);
    border: none;
    border-radius: 8px;
    color: #ffffff;
    font-size: 14px;
    font-weight: 700;
    padding: 12px 24px;
    letter-spacing: 0.3px;
}
QPushButton#btn_calibrate:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #388bfd, stop:1 #58a6ff);
}
QPushButton#btn_calibrate:pressed {
    background: #1f6feb;
}

/* ── Secondary action (Live Overlay) ── */
QPushButton#btn_overlay {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #238636, stop:1 #2ea043);
    border: none;
    border-radius: 8px;
    color: #ffffff;
    font-size: 14px;
    font-weight: 700;
    padding: 12px 24px;
    letter-spacing: 0.3px;
}
QPushButton#btn_overlay:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #2ea043, stop:1 #3fb950);
}
QPushButton#btn_overlay:pressed {
    background: #238636;
}

/* ── Dividers ── */
QFrame#divider {
    background-color: #21262d;
    max-height: 1px;
    border: none;
}

/* ── Status bar ── */
QStatusBar {
    background-color: #161b22;
    border-top: 1px solid #21262d;
    color: #8b949e;
    font-size: 11px;
}
"""


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _browse_file(
    parent: QWidget,
    title: str,
    filters: str,
    line_edit: QLineEdit,
    start_dir: str = "",
) -> None:
    path, _ = QFileDialog.getOpenFileName(parent, title, start_dir, filters)
    if path:
        line_edit.setText(path)

def _make_row(
    label_text: str,
    placeholder: str,
    default_value: str,
    parent: QWidget,
    browse_callback,
) -> tuple[QLineEdit, QWidget]:
    """Return (QLineEdit, row_widget)."""
    row = QWidget(parent)
    row_layout = QHBoxLayout(row)
    row_layout.setContentsMargins(0, 0, 0, 0)
    row_layout.setSpacing(8)

    lbl = QLabel(label_text, row)
    lbl.setObjectName("section_label")
    lbl.setFixedWidth(120)

    edit = QLineEdit(row)
    edit.setPlaceholderText(placeholder)
    edit.setText(default_value)

    btn = QPushButton("Browse …", row)
    btn.setObjectName("browse_btn")
    btn.setFixedWidth(80)
    btn.clicked.connect(browse_callback)

    row_layout.addWidget(lbl)
    row_layout.addWidget(edit, 1)
    row_layout.addWidget(btn)
    return edit, row


# ─────────────────────────────────────────────────────────────────────────────
# Home Page Widget
# ─────────────────────────────────────────────────────────────────────────────

class HomeWidget(QWidget):
    """The initial file selection screen."""
    
    start_calibration = Signal(str, str, str, str) # video, floor, model, calib
    start_overlay = Signal(str, str, str, str) # video, floor, model, calib

    def __init__(self, parent=None):
        super().__init__(parent)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(28, 28, 28, 20)
        main_layout.setSpacing(18)

        # ── Header ──────────────────────────────────────────────────────────
        title = QLabel("🔥 Hetmaps CV")
        title.setObjectName("title_label")

        subtitle = QLabel("Retail Analytics · Person Heatmap · Zone Calibration")
        subtitle.setObjectName("subtitle_label")

        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)

        divider = QFrame()
        divider.setObjectName("divider")
        divider.setFrameShape(QFrame.Shape.HLine)
        main_layout.addWidget(divider)

        # ── Input Files group ────────────────────────────────────────────────
        inputs_group = QGroupBox("Input Files")
        inputs_layout = QVBoxLayout(inputs_group)
        inputs_layout.setSpacing(10)

        # Video
        self.video_edit, video_row = _make_row(
            "Video File",
            "Select a .mp4 / .avi video …",
            str(DEFAULT_MODEL_PATH.parent.parent / "vid1.mp4"),
            inputs_group,
            self._browse_video,
        )
        inputs_layout.addWidget(video_row)

        # Floor plan
        self.floor_edit, floor_row = _make_row(
            "Floor Plan",
            "Select a floor plan image …",
            str(DEFAULT_FLOOR_PLAN_PATH),
            inputs_group,
            self._browse_floor,
        )
        inputs_layout.addWidget(floor_row)

        # Model
        self.model_edit, model_row = _make_row(
            "YOLO Model",
            "Select yolov8n-pose.pt …",
            str(DEFAULT_MODEL_PATH),
            inputs_group,
            self._browse_model,
        )
        inputs_layout.addWidget(model_row)

        main_layout.addWidget(inputs_group)

        # ── Output group ─────────────────────────────────────────────────────
        output_group = QGroupBox("Calibration / Output")
        output_layout = QVBoxLayout(output_group)
        output_layout.setSpacing(10)

        # Calibration JSON
        calib_row = QWidget(output_group)
        calib_row_layout = QHBoxLayout(calib_row)
        calib_row_layout.setContentsMargins(0, 0, 0, 0)
        calib_row_layout.setSpacing(8)

        calib_lbl = QLabel("Calibration JSON")
        calib_lbl.setObjectName("section_label")
        calib_lbl.setFixedWidth(120)

        self.calib_edit = QLineEdit(output_group)
        self.calib_edit.setPlaceholderText("Path to linked_zones.json …")
        self.calib_edit.setText(str(DEFAULT_CALIBRATION_PATH))

        calib_browse = QPushButton("Browse …")
        calib_browse.setObjectName("browse_btn")
        calib_browse.setFixedWidth(80)
        calib_browse.clicked.connect(self._browse_calib)

        calib_row_layout.addWidget(calib_lbl)
        calib_row_layout.addWidget(self.calib_edit, 1)
        calib_row_layout.addWidget(calib_browse)
        output_layout.addWidget(calib_row)

        note = QLabel(
            "ℹ  For calibration: the JSON will be created at the path above.\n"
            "   For live overlay: pick an existing calibration JSON."
        )
        note.setWordWrap(True)
        output_layout.addWidget(note)

        main_layout.addWidget(output_group)

        # ── Action buttons ───────────────────────────────────────────────────
        main_layout.addSpacerItem(
            QSpacerItem(0, 8, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        )

        btn_row = QWidget()
        btn_row_layout = QHBoxLayout(btn_row)
        btn_row_layout.setSpacing(14)
        btn_row_layout.setContentsMargins(0, 0, 0, 0)

        self.btn_calibrate = QPushButton("🎯  Open Calibration GUI")
        self.btn_calibrate.setObjectName("btn_calibrate")
        self.btn_calibrate.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_calibrate.setFixedHeight(48)
        self.btn_calibrate.clicked.connect(self._open_calibration)

        self.btn_overlay = QPushButton("▶  Run Live Overlay")
        self.btn_overlay.setObjectName("btn_overlay")
        self.btn_overlay.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_overlay.setFixedHeight(48)
        self.btn_overlay.clicked.connect(self._run_overlay)

        btn_row_layout.addWidget(self.btn_calibrate, 1)
        btn_row_layout.addWidget(self.btn_overlay, 1)

        main_layout.addWidget(btn_row)

    # ── Browse helpers ───────────────────────────────────────────────────────

    def _browse_video(self) -> None:
        _browse_file(
            self,
            "Select Video File",
            "Video Files (*.mp4 *.avi *.mov *.mkv *.webm);;All Files (*)",
            self.video_edit,
            str(Path(self.video_edit.text()).parent) if self.video_edit.text() else "",
        )

    def _browse_floor(self) -> None:
        _browse_file(
            self,
            "Select Floor Plan Image",
            "Image Files (*.png *.jpg *.jpeg *.bmp *.tiff);;All Files (*)",
            self.floor_edit,
            str(Path(self.floor_edit.text()).parent) if self.floor_edit.text() else "",
        )

    def _browse_model(self) -> None:
        _browse_file(
            self,
            "Select YOLO Pose Model",
            "Model Files (*.pt *.onnx);;All Files (*)",
            self.model_edit,
            str(Path(self.model_edit.text()).parent) if self.model_edit.text() else "",
        )

    def _browse_calib(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Calibration JSON Path",
            str(Path(self.calib_edit.text()).parent) if self.calib_edit.text() else "",
            "JSON Files (*.json);;All Files (*)",
        )
        if path:
            self.calib_edit.setText(path)

    # ── Validation ───────────────────────────────────────────────────────────

    def _validate_video(self) -> Optional[str]:
        v = self.video_edit.text().strip()
        if not v:
            QMessageBox.warning(self, "Missing Field", "Please select a video file.")
            return None
        if not Path(v).exists():
            QMessageBox.warning(self, "File Not Found", f"Video not found:\n{v}")
            return None
        return v

    def _validate_floor(self) -> Optional[str]:
        f = self.floor_edit.text().strip()
        if not f:
            QMessageBox.warning(self, "Missing Field", "Please select a floor plan image.")
            return None
        if not Path(f).exists():
            QMessageBox.warning(self, "File Not Found", f"Floor plan not found:\n{f}")
            return None
        return f

    def _validate_model(self) -> Optional[str]:
        m = self.model_edit.text().strip()
        if not m:
            QMessageBox.warning(self, "Missing Field", "Please select a YOLO model file.")
            return None
        if not Path(m).exists():
            QMessageBox.warning(self, "File Not Found", f"Model not found:\n{m}")
            return None
        return m

    def _validate_calib(self) -> Optional[str]:
        c = self.calib_edit.text().strip()
        if not c:
            QMessageBox.warning(self, "Missing Field", "Please set a calibration JSON path.")
            return None
        return c

    # ── Actions ──────────────────────────────────────────────────────────────

    def _open_calibration(self) -> None:
        video = self._validate_video()
        if video is None: return
        floor = self._validate_floor()
        if floor is None: return
        model = self._validate_model()
        if model is None: return
        calib = self._validate_calib()
        if calib is None: return

        self.start_calibration.emit(video, floor, model, calib)

    def _run_overlay(self) -> None:
        video = self._validate_video()
        if video is None: return
        model = self._validate_model()
        if model is None: return
        calib = self.calib_edit.text().strip()
        if not calib:
            QMessageBox.warning(self, "Missing Field", "Please set the calibration JSON path.")
            return
        if not Path(calib).exists():
            QMessageBox.warning(
                self,
                "File Not Found",
                f"Calibration JSON not found:\n{calib}\n\nRun calibration first.",
            )
            return

        self.start_overlay.emit(video, self.floor_edit.text().strip(), model, calib)


# ─────────────────────────────────────────────────────────────────────────────
# Live Overlay Page Widget
# ─────────────────────────────────────────────────────────────────────────────

class LiveOverlayWidget(QWidget):
    """Displays the live video and heatmap feeds without opening external windows."""
    
    stop_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker = None

        layout = QVBoxLayout(self)

        # Video frames container
        frames_layout = QHBoxLayout()
        
        self.video_label = QLabel("Loading Camera Feed...")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setStyleSheet("background-color: #000; border: 1px solid #30363d;")
        self.video_label.setMinimumSize(400, 300)

        self.heatmap_label = QLabel("Loading Heatmap...")
        self.heatmap_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.heatmap_label.setStyleSheet("background-color: #000; border: 1px solid #30363d;")
        self.heatmap_label.setMinimumSize(400, 300)

        frames_layout.addWidget(self.video_label, 1)
        frames_layout.addWidget(self.heatmap_label, 1)

        layout.addLayout(frames_layout, 1)

        # Controls
        controls_layout = QHBoxLayout()
        self.btn_stop = QPushButton("Stop & Go Back")
        self.btn_stop.clicked.connect(self._on_stop_clicked)
        controls_layout.addStretch()
        controls_layout.addWidget(self.btn_stop)
        controls_layout.addStretch()

        layout.addLayout(controls_layout)

    def start_processing(self, video_path: str, floor_path: str, model_path: str, calib_path: str):
        from hetmaps_cv.tools.live_overlay import LiveOverlayWorker
        
        self.worker = LiveOverlayWorker(
            video_path=video_path,
            calibration_path=calib_path,
            model_path=model_path,
            floor_plan_path=floor_path,
            save_video=True,
            parent=self
        )
        self.worker.frames_ready.connect(self._update_frames)
        self.worker.finished_processing.connect(self._on_finished)
        self.worker.error_occurred.connect(self._on_error)
        self.worker.start()

    @Slot(np.ndarray, np.ndarray)
    def _update_frames(self, display_bgr: np.ndarray, heatmap_bgr: np.ndarray):
        # Update camera feed
        h, w, ch = display_bgr.shape
        bytes_per_line = ch * w
        img = QImage(display_bgr.data, w, h, bytes_per_line, QImage.Format.Format_BGR888)
        pix = QPixmap.fromImage(img)
        self.video_label.setPixmap(pix.scaled(self.video_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

        # Update heatmap feed
        h2, w2, ch2 = heatmap_bgr.shape
        bytes_per_line2 = ch2 * w2
        img2 = QImage(heatmap_bgr.data, w2, h2, bytes_per_line2, QImage.Format.Format_BGR888)
        pix2 = QPixmap.fromImage(img2)
        self.heatmap_label.setPixmap(pix2.scaled(self.heatmap_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def _on_stop_clicked(self):
        if self.worker and self.worker.isRunning():
            self.btn_stop.setEnabled(False)
            self.btn_stop.setText("Stopping...")
            self.worker.stop()
        else:
            self.stop_requested.emit()

    @Slot(Path)
    def _on_finished(self, output_dir: Path):
        self.btn_stop.setEnabled(True)
        self.btn_stop.setText("Stop & Go Back")
        self.stop_requested.emit()
        
    @Slot(str)
    def _on_error(self, err_msg: str):
        QMessageBox.critical(self, "Error", err_msg)
        self._on_stop_clicked()


# ─────────────────────────────────────────────────────────────────────────────
# Main Unified Window
# ─────────────────────────────────────────────────────────────────────────────

class HetmapsUnifiedApp(QMainWindow):
    """
    Main application window that holds the QStackedWidget to transition 
    between Home, Calibration, and Live Overlay seamlessly.
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hetmaps CV")
        self.setMinimumSize(800, 600)
        self.setStyleSheet(_DARK_STYLE)

        self.stack = QStackedWidget(self)
        self.setCentralWidget(self.stack)

        # Page 0: Home Launcher
        self.home_page = HomeWidget(self)
        self.home_page.start_calibration.connect(self.show_calibration)
        self.home_page.start_overlay.connect(self.show_overlay)
        self.stack.addWidget(self.home_page)
        
        # We will dynamically create Page 1 (Calibration) and Page 2 (Overlay)
        # to ensure they use the latest selected files, rather than instantiating them now.

        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Ready — select your files and choose an action.")

    def show_home(self):
        # Clean up dynamically created widgets if any
        while self.stack.count() > 1:
            widget = self.stack.widget(1)
            self.stack.removeWidget(widget)
            widget.deleteLater()
            
        self.stack.setCurrentIndex(0)
        self.resize(800, 600)
        self.statusBar().showMessage("Ready.")

    def show_calibration(self, video_path: str, floor_path: str, model_path: str, calib_path: str):
        from hetmaps_cv.tools.zone_link_calibration import ZoneLinkCalibrationWidget
        
        self.statusBar().showMessage("Opening calibration editor …")
        
        try:
            calib_widget = ZoneLinkCalibrationWidget(
                video_path=video_path,
                floor_plan_path=floor_path,
                output_path=calib_path,
                parent=self
            )
            # Store these to pass to overlay if user clicks "Start Calibration & Overlay"
            calib_widget._video_path = video_path
            calib_widget._floor_path = floor_path
            calib_widget._model_path = model_path
            calib_widget._calib_path = calib_path
            
            calib_widget.finished.connect(self._on_calibration_finished)
            
            self.stack.addWidget(calib_widget)
            self.stack.setCurrentWidget(calib_widget)
            
            self.resize(1400, 900)
        except Exception as exc:
            QMessageBox.critical(self, "Error", str(exc))
            self.statusBar().showMessage("Failed to open calibration editor.")

    def _on_calibration_finished(self, start_overlay: bool):
        calib_widget = self.sender()
        if start_overlay:
            # Transition to live overlay directly
            self.show_overlay(
                calib_widget._video_path,
                calib_widget._floor_path,
                calib_widget._model_path,
                calib_widget._calib_path
            )
        else:
            self.show_home()

    def show_overlay(self, video_path: str, floor_path: str, model_path: str, calib_path: str):
        self.statusBar().showMessage("Running live overlay …")
        
        try:
            overlay_widget = LiveOverlayWidget(self)
            overlay_widget.stop_requested.connect(self.show_home)
            self.stack.addWidget(overlay_widget)
            self.stack.setCurrentWidget(overlay_widget)
            
            self.resize(1200, 800)
            overlay_widget.start_processing(video_path, floor_path, model_path, calib_path)
            
        except Exception as exc:
            QMessageBox.critical(self, "Error", str(exc))
            self.show_home()


def run_launcher() -> None:
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    window = HetmapsUnifiedApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_launcher()
