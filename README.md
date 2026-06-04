# Hetmaps CV Core 

Hetmaps CV Core is a Retail Analytics Computer Vision Pipeline that uses YOLOv8 for person detection and pose estimation to generate real-time spatial heatmaps of customer activity. 

This project maps 2D camera feeds to a top-down floor plan by establishing a homography perspective matrix (camera-to-floor calibration). It then tracks people over time, registers interactions with specific retail zones, and outputs rich tracking and heatmap data.

---

## 1. Prerequisites

Before running the project, you need Python installed (version 3.9 to 3.12 recommended).

If you haven't already, install the project dependencies in your virtual environment:

```powershell
# 1. Create and activate your virtual environment (if not already done)
python -m venv .venv
.\.venv\Scripts\activate

# 2. Install dependencies
python -m pip install -r requirements.txt

# 3. Install the package in editable mode
python -m pip install -e . --no-deps
```

> **Note:** If you see a pip version warning, you can ignore it or upgrade pip.

---

## 2. Launching the Unified Application

The entire application has been consolidated into a single, unified graphical interface. You no longer need to run multiple command-line scripts to calibrate zones or view live processing.

Run the launcher using your virtual environment:

```powershell
.\.venv\Scripts\python.exe launch.py
```

---

## 3. How to Use the Application

When the Unified Launcher opens, you will see the **Home Screen**.

### Step A: Select Your Input Files
Use the **Browse …** buttons to locate the necessary files:
1. **Video File:** Select a video to process (e.g., `vid1.mp4`).
2. **Floor Plan:** Select the top-down map of your retail space (e.g., `test_assets\floor_maps\floor_plan.png`).
3. **YOLO Model:** Select the YOLO pose model (e.g., `models\yolov8n-pose.pt`).
4. **Calibration JSON:** Specify where to save the zone mapping file, or select an existing one to load it (e.g., `calibrations\linked_zones.json`).

### Step B: Calibrate Camera Zones (If needed)
If you do not have an existing calibration file for your video, click **🎯 Open Calibration GUI**. 

1. **Draw Camera Zone:** Left-click on the camera frame to draw 4 points outlining a product zone (e.g., a display table). The polygon will auto-close on the 4th click.
2. **Draw Floor Zone:** Left-click on the floor plan image to draw 4 matching points representing that exact same physical area from a top-down perspective.
3. Click **Add Linked Pair** to link them.
4. Repeat this for as many zones as you want. 
5. When finished, click **Start Calibration & Overlay**. This will save the configuration to your Calibration JSON and instantly begin live processing.

*(If you make a mistake while drawing, right-click to undo a point, or click "Reset Current Pair").*

### Step C: Run Live Overlay
If you already have a saved Calibration JSON for your video, you can skip calibration entirely and just click **▶ Run Live Overlay** from the Home Screen.

The application will seamlessly transition to the **Live Video Player**, where you will see:
- **Left Panel:** The original camera feed overlaid with YOLO bounding boxes, wrist trackers, and drawn zones.
- **Right Panel:** The live, real-time top-down heatmap being generated on your floor plan.

Click **Stop & Go Back** at any time to cleanly halt the video processing.

---

## 4. Generated Outputs

Whenever you stop a Live Overlay run, the system saves analytics data in the `test_run_output_live/` folder under a subdirectory named after your video (e.g., `test_run_output_live/vid1/`).

You will find:
- `tracked_video.mp4`: A recording of the left-panel camera overlay.
- `detections.json`: Raw YOLO bounding box and pose coordinates for every frame.
- `tracking_data.json`: Trajectories and paths of tracked individuals.
- `stop_events.json`: Logs of when a person stood still within a registered zone.
- `interaction_events.json`: Processed logs of specific product interactions.
- `heatmap_data.json`: A summary matrix of spatial density for the heatmap.

---

## 5. Troubleshooting

- **GUI Doesn't Open:** Ensure `PySide6` is installed correctly via `pip install PySide6`.
- **"Video not found" Error:** Double-check the absolute paths you selected using the "Browse" buttons.
- **ModuleNotFoundError: No module named 'hetmaps_cv':** You forgot to run `pip install -e .` from within the root directory.
