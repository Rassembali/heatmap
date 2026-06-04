# Hetmaps CV Core - Complete Pipeline Diagram

## Full Pipeline: From Calibration to Heatmap

```mermaid
flowchart TD
    A[GUI Calibration] --> B[Draw 4 linked points per zone]
    B --> C[Save video_points and floor_points]
    C --> D[OpenCV findHomography + RANSAC]
    D --> E[Compute homography matrix H per zone]
    E --> F[Load video stream]
    F --> G[YOLOv8 Pose detects person]
    G --> H[Get bounding box and keypoints]
    H --> I[Extract foot point / bottom center]
    I --> J[Select matching zone homography]
    J --> K[Project camera point to floor point]
    K --> L[Store projected floor coordinates]
    L --> M[Accumulate points over frames]
    M --> N[Apply Gaussian blobs]
    N --> O[Create density heatmap]
    O --> P[Overlay heatmap on floor plan]
    P --> Q[Live visualization and saved outputs]

    C --- C1[Linked zones contain paired camera and floor coordinates]
    E --- E1[H encodes perspective, scale, rotation, translation]
    G --- G1[Detection tells where the person is in the camera image]
    I --- I1[Foot position is used because it matches where the person stands]
    M --- M1[More visits to same area increase intensity]
    N --- N1[Gaussian blur smooths the map into a heat field]
```

## How to Use This Diagram

1. **Copy the mermaid code** above
2. **Paste in any of these tools:**
   - GitHub markdown (renders automatically)
   - Mermaid.live (https://mermaid.live)
   - VS Code with Markdown Preview Mermaid Support
   - Confluence, Notion, or other wiki tools with Mermaid support

## Key Pipeline Stages Explained

### Stage 1: Calibration (GUI)
- User draws 4 linked point correspondences per zone
- Points are saved as paired coordinates (camera ↔ floor)

### Stage 2: Homography Computation
- OpenCV solves for the 3×3 transformation matrix H
- H encodes: angle, perspective, scale, translation
- One H matrix per calibrated zone

### Stage 3: Real-Time Detection
- YOLOv8 Pose model detects persons in each video frame
- Returns bounding box (x1, y1, x2, y2)
- Includes keypoints (optional, not always used)

### Stage 4: Foot Point Extraction
- Extract the foot position (bottom center of bbox)
- Formula: cx = (x1 + x2) / 2, foot_y = y2
- This is the person's actual standing position

### Stage 5: Homography Projection
- Select the correct H matrix for the detection zone
- Apply transformation: Point_floor = H × Point_camera
- Convert pixel coordinates → real-world floor coordinates

### Stage 6: Heatmap Accumulation
- For each projected floor point, add a Gaussian blob
- Gaussian creates smooth distribution (not hard dots)
- Multiple blobs stack → higher intensity in popular areas

### Stage 7: Visualization
- Normalize heatmap to 0-1 range
- Apply hot colormap (blue=cold, red=hot)
- Overlay on floor plan image
- Display live or save as output

---

## Quick Reference: Libraries Used

| Library | Purpose |
|---------|---------|
| **OpenCV** (cv2) | Image processing, homography computation, perspective transforms |
| **NumPy** | 2D arrays, mathematical operations, Gaussian calculations |
| **YOLOv8** (ultralytics) | Person detection and pose estimation |
| **Matplotlib** | Colormaps and visualization |
| **PySide6** | Qt GUI for interactive calibration |

---

## Mathematical Summary

### Homography Matrix
```
H (3×3) = [[h11, h12, h13],
           [h21, h22, h23],
           [h31, h32, h33]]
```
- Contains 9 values computed from 4 point pairs
- Encodes: rotation, scale, translation, perspective

### Point Projection
```
[x_floor]     [h11  h12  h13]   [x_camera]
[y_floor]  =  [h21  h22  h23] × [y_camera]
[w       ]     [h31  h32  h33]   [1       ]

Normalized result: (x_floor/w, y_floor/w)
```

### Gaussian Blob
```
Gaussian(x, y) = e^(-(x² + y²) / 2σ²)
where σ = 10 (configurable smoothing)
```

---

**This diagram and pipeline explanation is ready for your interview!** 🎯
