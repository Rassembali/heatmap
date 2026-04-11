#!/usr/bin/env python3
"""Example entry point for the live overlay runner."""

from hetmaps_cv.tools.live_overlay import run_live_overlay


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the live overlay heatmap view")
    parser.add_argument("--video", required=True, help="Path to the input video")
    parser.add_argument("--calibration", required=True, help="Path to the linked-zone calibration JSON")
    parser.add_argument("--model", default="models/yolov8n-pose.pt", help="Path to the YOLO pose model")
    parser.add_argument("--floor-plan", default=None, help="Optional floor plan image path")
    parser.add_argument("--output-dir", default="test_run_output_live", help="Output directory")
    parser.add_argument("--no-save-video", action="store_true", help="Disable tracked video recording")
    args = parser.parse_args()

    run_live_overlay(
        video_path=args.video,
        calibration_path=args.calibration,
        model_path=args.model,
        floor_plan_path=args.floor_plan,
        output_dir=args.output_dir,
        save_video=not args.no_save_video,
    )
