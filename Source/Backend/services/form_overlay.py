# ==============================================================================
# OpenCV Biomechanics Form Overlay & Dynamic View Watermark Renderer
# Renders Skeleton, Joint Angles, and View-Specific Biomechanics Watermarks
# ==============================================================================

import cv2
import numpy as np
from typing import Dict, Any, Tuple, List, Optional
from config import (
    VIEW_SIDE,
    VIEW_FRONT_BACK,
    VIEW_DIAGONAL,
    PUSHUP_ELBOW_DOWN_THRESHOLD,
    PUSHUP_BODY_MIN_ANGLE,
    SQUAT_KNEE_BOTTOM_THRESHOLD,
    SQUAT_TRUNK_LEAN_MAX_DEG,
    PUSHUP_FRONT_ELBOW_FLARE_MAX_ANGLE,
    SQUAT_FRONT_VALGUS_RATIO_THRESHOLD
)

# Colors in BGR
COLOR_GREEN = (94, 197, 34)       # Ideal / Pass (Primary Green)
COLOR_YELLOW = (11, 158, 245)     # Warning / Sub-optimal (Amber)
COLOR_RED = (68, 68, 239)         # Bad / Deviation (Red)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_CYAN = (255, 255, 0)

# COCO 17 Keypoints pairs
SKELETON_PAIRS = [
    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10), # Upper body arms & shoulders
    (5, 11), (6, 12), (11, 12),              # Torso
    (11, 13), (13, 15), (12, 14), (14, 16)   # Lower body legs
]

def draw_skeleton_and_joints(
    frame: np.ndarray,
    kps: np.ndarray,
    highlight_color: Tuple[int, int, int] = COLOR_GREEN
):
    """Draws skeleton lines and joint keypoints for the locked target subject"""
    for pt1_idx, pt2_idx in SKELETON_PAIRS:
        if pt1_idx < len(kps) and pt2_idx < len(kps):
            c1 = kps[pt1_idx][2] if kps.shape[1] > 2 else 1.0
            c2 = kps[pt2_idx][2] if kps.shape[1] > 2 else 1.0
            if c1 > 0.25 and c2 > 0.25:
                p1 = (int(kps[pt1_idx][0]), int(kps[pt1_idx][1]))
                p2 = (int(kps[pt2_idx][0]), int(kps[pt2_idx][1]))
                cv2.line(frame, p1, p2, highlight_color, 3)

    for i in range(min(17, len(kps))):
        conf = kps[i][2] if kps.shape[1] > 2 else 1.0
        if conf > 0.25:
            px, py = int(kps[i][0]), int(kps[i][1])
            cv2.circle(frame, (px, py), 5, COLOR_WHITE, -1)
            cv2.circle(frame, (px, py), 6, highlight_color, 2)

def draw_form_watermark_hud(
    frame: np.ndarray,
    exercise_mode: str,
    view_mode: str,
    reps: int,
    state: str,
    depth_level: str,
    primary_angle: float,
    joint_pos: Tuple[float, float],
    trunk_metric: float,
    front_metric: float,
    is_multi_person: bool = False
):
    """
    Renders view-adaptive biomechanics watermark HUD suitable for detected view:
    - Side view: Primary joint angle (Elbow/Knee), Trunk Lean/Spine straightness
    - Front view: Elbow Flare / Knee Valgus, Left-Right Asymmetry, Depth drop
    - Diagonal view: Blended metrics + diagonal view notice
    """
    h, w = frame.shape[:2]
    is_pushup = "push" in exercise_mode.lower()

    # 1. Top-Left HUD Card: Rep Counter & State
    hud_w, hud_h = 290, 115
    cv2.rectangle(frame, (18, 18), (18 + hud_w, 18 + hud_h), (20, 20, 20), -1)
    cv2.rectangle(frame, (18, 18), (18 + hud_w, 18 + hud_h), COLOR_GREEN, 2)

    cv2.putText(frame, f"REPS: {reps}", (32, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.85, COLOR_WHITE, 2)
    state_color = COLOR_GREEN if state in ("DOWN", "BOTTOM") else COLOR_YELLOW
    cv2.putText(frame, f"STATE: {state}", (32, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.60, state_color, 2)
    cv2.putText(frame, f"DEPTH: {depth_level.upper()}", (32, 108), cv2.FONT_HERSHEY_SIMPLEX, 0.55, COLOR_CYAN, 2)

    # 2. Top-Right View Angle Badge & Warning
    view_text = "SIDE VIEW" if view_mode == VIEW_SIDE else ("FRONT VIEW (EST.)" if view_mode == VIEW_FRONT_BACK else "DIAG VIEW (EST.)")
    view_badge_w = 230
    cv2.rectangle(frame, (w - view_badge_w - 18, 18), (w - 18, 54), (20, 20, 20), -1)
    badge_border = COLOR_GREEN if view_mode == VIEW_SIDE else COLOR_YELLOW
    cv2.rectangle(frame, (w - view_badge_w - 18, 18), (w - 18, 54), badge_border, 2)
    cv2.putText(
        frame,
        view_text,
        (w - view_badge_w - 6, 42),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.58,
        COLOR_WHITE,
        2
    )

    if is_multi_person:
        cv2.putText(
            frame,
            "LOCK: 1 TARGET",
            (w - view_badge_w - 6, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.50,
            COLOR_YELLOW,
            2
        )

    # 3. Dynamic Watermark Metrics Box (Bottom-Right / Side Adaptive)
    watermark_w, watermark_h = 320, 100
    wm_x = w - watermark_w - 18
    wm_y = h - watermark_h - 18
    cv2.rectangle(frame, (wm_x, wm_y), (wm_x + watermark_w, wm_y + watermark_h), (15, 15, 15), -1)
    cv2.rectangle(frame, (wm_x, wm_y), (wm_x + watermark_w, wm_y + watermark_h), (70, 70, 70), 1)

    if view_mode == VIEW_FRONT_BACK:
        # Front View Watermark: Elbow Flare (Push-up) or Knee Valgus (Squat)
        if is_pushup:
            flare_val = front_metric
            flare_color = COLOR_GREEN if flare_val <= PUSHUP_FRONT_ELBOW_FLARE_MAX_ANGLE else COLOR_RED
            cv2.putText(frame, "BIOMECHANICS (FRONT)", (wm_x + 12, wm_y + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.50, COLOR_WHITE, 1)
            cv2.putText(frame, f"Elbow Flare: {int(flare_val)} deg", (wm_x + 12, wm_y + 52), cv2.FONT_HERSHEY_SIMPLEX, 0.60, flare_color, 2)
            cv2.putText(frame, "Ideal: 35-65 deg (Arrowhead)", (wm_x + 12, wm_y + 80), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 180, 180), 1)
        else:
            valgus_ratio = front_metric
            valgus_color = COLOR_GREEN if valgus_ratio >= SQUAT_FRONT_VALGUS_RATIO_THRESHOLD else COLOR_RED
            valgus_label = "NORMAL" if valgus_ratio >= SQUAT_FRONT_VALGUS_RATIO_THRESHOLD else "VALGUS (CAVING)"
            cv2.putText(frame, "BIOMECHANICS (FRONT)", (wm_x + 12, wm_y + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.50, COLOR_WHITE, 1)
            cv2.putText(frame, f"Knee Align: {valgus_label}", (wm_x + 12, wm_y + 52), cv2.FONT_HERSHEY_SIMPLEX, 0.55, valgus_color, 2)
            cv2.putText(frame, "Knees should track toes", (wm_x + 12, wm_y + 80), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 180, 180), 1)

    else:
        # Side or Diagonal View Watermark: Primary Angle + Trunk Stability
        if is_pushup:
            body_angle = trunk_metric
            body_color = COLOR_GREEN if body_angle >= PUSHUP_BODY_MIN_ANGLE else COLOR_RED
            cv2.putText(frame, "BIOMECHANICS (SAGITTAL)", (wm_x + 12, wm_y + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.50, COLOR_WHITE, 1)
            cv2.putText(frame, f"Elbow Angle: {int(primary_angle)} deg", (wm_x + 12, wm_y + 52), cv2.FONT_HERSHEY_SIMPLEX, 0.58, COLOR_CYAN, 2)
            cv2.putText(frame, f"Core Straight: {int(body_angle)} deg", (wm_x + 12, wm_y + 80), cv2.FONT_HERSHEY_SIMPLEX, 0.52, body_color, 2)
        else:
            lean_angle = trunk_metric
            lean_color = COLOR_GREEN if lean_angle <= SQUAT_TRUNK_LEAN_MAX_DEG else COLOR_RED
            cv2.putText(frame, "BIOMECHANICS (SAGITTAL)", (wm_x + 12, wm_y + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.50, COLOR_WHITE, 1)
            cv2.putText(frame, f"Knee Angle: {int(primary_angle)} deg", (wm_x + 12, wm_y + 52), cv2.FONT_HERSHEY_SIMPLEX, 0.58, COLOR_CYAN, 2)
            cv2.putText(frame, f"Trunk Lean: {int(lean_angle)} deg (vert)", (wm_x + 12, wm_y + 80), cv2.FONT_HERSHEY_SIMPLEX, 0.52, lean_color, 2)

    # 4. Joint Angle Callout on the athlete's body
    if joint_pos[0] > 0 and joint_pos[1] > 0:
        angle_pos = (int(joint_pos[0]) + 12, int(joint_pos[1]) - 8)
        cv2.putText(
            frame,
            f"{int(primary_angle)} deg",
            angle_pos,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            COLOR_CYAN,
            2
        )
