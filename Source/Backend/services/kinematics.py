import math
from typing import Tuple, Optional, Any
from config import EMA_ALPHA

try:
    import numpy as np
except ImportError:
    np = None

class EmaFilter:
    """Exponential Moving Average Filter for Keypoint Noise & Jitter Reduction (Section 2.5.1)"""
    def __init__(self, alpha: float = EMA_ALPHA):
        self.alpha = alpha
        self.prev_keypoints: Optional[Any] = None

    def filter(self, current_keypoints: Any) -> Any:
        if self.prev_keypoints is None:
            if hasattr(current_keypoints, "copy"):
                self.prev_keypoints = current_keypoints.copy()
            else:
                self.prev_keypoints = current_keypoints
            return current_keypoints

        # EMA formula: S_t = alpha * Y_t + (1 - alpha) * S_{t-1}
        try:
            smoothed = self.alpha * current_keypoints + (1.0 - self.alpha) * self.prev_keypoints
            self.prev_keypoints = smoothed.copy() if hasattr(smoothed, "copy") else smoothed
            return smoothed
        except Exception:
            return current_keypoints

        # EMA formula: S_t = alpha * Y_t + (1 - alpha) * S_{t-1}
        smoothed = self.alpha * current_keypoints + (1.0 - self.alpha) * self.prev_keypoints
        self.prev_keypoints = smoothed.copy()
        return smoothed

def calculate_angle_2d(
    pt1: Tuple[float, float],
    pt2: Tuple[float, float],
    pt3: Tuple[float, float]
) -> float:
    """
    Calculates 2D joint angle at vertex pt2 using atan2 trigonometry (Section 3.3.1).
    Returns angle in degrees [0.0, 180.0].
    """
    x1, y1 = pt1
    x2, y2 = pt2
    x3, y3 = pt3

    # Vector 21 and Vector 23
    v21 = (x1 - x2, y1 - y2)
    v23 = (x3 - x2, y3 - y2)

    # Angle using atan2
    angle_rad = math.atan2(v23[1], v23[0]) - math.atan2(v21[1], v21[0])
    angle_deg = abs(math.degrees(angle_rad))

    if angle_deg > 180.0:
        angle_deg = 360.0 - angle_deg

    return angle_deg

def calculate_spine_straightness(
    shoulder: Tuple[float, float],
    hip: Tuple[float, float],
    ankle: Tuple[float, float]
) -> float:
    """Calculates spine alignment angle from Shoulder -> Hip -> Ankle"""
    return calculate_angle_2d(shoulder, hip, ankle)

def calculate_distance_2d(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    """Euclidean distance between two 2D points"""
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])

def calculate_vertical_tilt(shoulder: Tuple[float, float], hip: Tuple[float, float]) -> float:
    """
    Calculates forward lean angle of trunk (Shoulder - Hip) relative to vertical axis.
    Returns angle in degrees [0.0, 90.0].
    0° = perfectly upright vertical torso.
    30°-45° = typical natural forward lean in deep squat.
    > 45° = excessive forward lean / hunching (ค่าประมาณ ต้องปรับเทียบ).
    """
    dx = shoulder[0] - hip[0]
    dy = shoulder[1] - hip[1] # Note: y increases downward in image coordinates
    # For upright torso, shoulder is above hip so dy < 0
    return math.degrees(math.atan2(abs(dx), max(1e-4, abs(dy))))

def calculate_elbow_flare(
    shoulder: Tuple[float, float],
    elbow: Tuple[float, float],
    hip: Tuple[float, float]
) -> float:
    """
    Calculates elbow flare angle (angle between upper arm and torso) in front view.
    Ideal sports science push-up: 35° - 65°. Flare > 75° puts shoulder impingement risk.
    """
    return calculate_angle_2d(elbow, shoulder, hip)

def calculate_valgus_ratio(
    l_knee: Tuple[float, float],
    r_knee: Tuple[float, float],
    l_ankle: Tuple[float, float],
    r_ankle: Tuple[float, float]
) -> float:
    """
    Calculates knee-to-ankle distance ratio for squat in front view.
    Ratio < SQUAT_FRONT_VALGUS_RATIO_THRESHOLD indicates inward knee caving (Knee Valgus).
    (ค่าประมาณ ต้องปรับเทียบ)
    """
    knee_dist = calculate_distance_2d(l_knee, r_knee)
    ankle_dist = calculate_distance_2d(l_ankle, r_ankle)
    if ankle_dist < 1e-3:
        return 1.0
    return knee_dist / ankle_dist
