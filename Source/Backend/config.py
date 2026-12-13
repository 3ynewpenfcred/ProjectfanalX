# ==============================================================================
# Biomechanics Ground Truth & System Configuration (Senior Project BSIT68T3-10)
# Bodyweight Exercise Form Checking Application Using Image Processing
# ==============================================================================

import os

# ------------------------------------------------------------------------------
# 1. Server & System Settings
# ------------------------------------------------------------------------------
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 8000))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
os.makedirs(STATIC_DIR, exist_ok=True)

# ------------------------------------------------------------------------------
# 2. YOLOv26 Pose Model Settings
# ------------------------------------------------------------------------------
MODEL_DIR = os.getenv("MODEL_DIR", os.path.abspath(os.path.join(BASE_DIR, "..", "Models")))
YOLO_MODEL_NAME = os.getenv(
    "YOLO_MODEL_NAME",
    os.path.join(MODEL_DIR, "yolo26l-pose.pt")
)

# COCO Keypoint Standard Indices (17 Keypoints)
NOSE = 0
LEFT_EYE = 1
RIGHT_EYE = 2
LEFT_EAR = 3
RIGHT_EAR = 4
LEFT_SHOULDER = 5
RIGHT_SHOULDER = 6
LEFT_ELBOW = 7
RIGHT_ELBOW = 8
LEFT_WRIST = 9
RIGHT_WRIST = 10
LEFT_HIP = 11
RIGHT_HIP = 12
LEFT_KNEE = 13
RIGHT_KNEE = 14
LEFT_ANKLE = 15
RIGHT_ANKLE = 16

# ------------------------------------------------------------------------------
# 3. Biomechanics Ground Truth Standards & Thresholds (Sports Science)
# ------------------------------------------------------------------------------

# --- A. PUSH-UP (วิดพื้น - Angle at Elbow Flexion & Body Straightness) ---
# 1. Lowering (Eccentric Phase): Elbow angle must drop below 95° for a valid deep rep.
PUSHUP_ELBOW_DOWN_THRESHOLD = 95.0      # <= 95° = Reached bottom phase
# 2. Ascending (Concentric Phase): Elbow angle must reach at least 150° for full lockout/extension.
PUSHUP_ELBOW_UP_THRESHOLD = 150.0       # >= 150° = Reached top standing phase
# 3. Core/Body Alignment Angle (Shoulder - Hip - Ankle):
# Ideal straight body line is 180°. Angle < 155° indicates hip sagging or back arching.
PUSHUP_BODY_MIN_ANGLE = 155.0           # Minimum acceptable body alignment angle (deg)
PUSHUP_BODY_MAX_ANGLE = 185.0           # Maximum acceptable range (deg)

# --- B. SQUAT (สควอท - Angle at Knee Flexion & Spine Alignment) ---
# Straub & Powers (2024) Biomechanics Reference:
# Flexion angle convention: 0° = fully extended standing upright.
# - 0° to 90° flexion (Internal angle 180° down to 90°): Quarter / Half / Shallow
# - 90° to 110° flexion (Internal angle 90° down to 70°): Parallel / Medium (Thigh parallel)
# - 110° to 135° flexion (Internal angle 70° down to 45°): Deep squat
# Internal angle conversion: internal_angle = 180.0 - flexion_angle
SQUAT_KNEE_BOTTOM_THRESHOLD = 100.0     # <= 100° internal angle (flexion >= 80°) = Valid bottom phase
SQUAT_KNEE_STANDING_THRESHOLD = 160.0   # >= 160° internal angle (flexion <= 20°) = Fully standing up

# Squat depth categories (Straub & Powers 2024)
DEPTH_QUARTER = "quarter"               # Internal angle 100° - 135° (Flexion 45° - 80°)
DEPTH_HALF = "half"                     # Internal angle 90° - 100° (Flexion 80° - 90°)
DEPTH_PARALLEL = "parallel"             # Internal angle 70° - 90° (Flexion 90° - 110°)
DEPTH_DEEP = "deep"                     # Internal angle < 70° (Flexion > 110°)

# Squat Trunk Forward Lean relative to vertical axis (ไหล่-สะโพก เทียบแนวดิ่ง)
# หมายเหตุ: ไม่พบงานวิจัยที่กำหนดเกณฑ์ลำตัวเอนไปหน้าไม่เกินเท่าไรที่ยอมรับได้แน่นอน (ค่าประมาณ ต้องปรับเทียบ)
SQUAT_TRUNK_LEAN_MAX_DEG = 45.0         # องศาเอนไปข้างหน้าเทียบแนวดิ่งสูงสุดที่ยอมรับได้ (ค่าประมาณ ต้องปรับเทียบ)
SQUAT_TRUNK_LEAN_WARN_DEG = 35.0        # องศาเอนเริ่มเตือน (ค่าประมาณ ต้องปรับเทียบ)

# Normalized displacement for Squat (เพื่อไม่ให้ขึ้นกับระยะกล้อง)
# ระยะสะโพกลดลงในแนวดิ่งเทียบกับความยาวลำตัว (ค่าประมาณ ต้องปรับเทียบ)
SQUAT_HIP_DROP_MIN_RATIO = 0.20         # สัดส่วนลดระดับสะโพกขั้นต่ำเทียบความยาวลำตัว (ค่าประมาณ ต้องปรับเทียบ)
SQUAT_HIP_DROP_DEEP_RATIO = 0.35        # สัดส่วนลดระดับสะโพกระดับลึก (ค่าประมาณ ต้องปรับเทียบ)

# ------------------------------------------------------------------------------
# 4. Multi-Camera View Detection (Side, Front/Back, Diagonal)
# ------------------------------------------------------------------------------
VIEW_SIDE = "side"
VIEW_FRONT_BACK = "front_back"
VIEW_DIAGONAL = "diagonal"

# Ratio of shoulder width to torso length (||L_sh - R_sh|| / ||Mid_sh - Mid_hip||)
# หมายเหตุ: เกณฑ์ตรวจจับมุมกล้องอัตโนมัติ (ค่าประมาณ ต้องปรับเทียบ)
VIEW_SHOULDER_TORSO_RATIO_SIDE_MAX = 0.42    # ต่ำกว่านี้คือมุมข้าง (ค่าประมาณ ต้องปรับเทียบ)
VIEW_SHOULDER_TORSO_RATIO_FRONT_MIN = 0.70   # สูงกว่านี้คือมุมหน้า/หลัง (ค่าประมาณ ต้องปรับเทียบ)
VIEW_SMOOTHING_WINDOW = 15                   # จำนวนเฟรมสำหรับ smoothing / hysteresis

# Front view normalized metrics (เนื่องจากมุม 2D มี foreshortening ห้ามใช้มุมข้อต่อ 2D เป็นตัวตัดสินหลัก)
# หมายเหตุ: ข้อจำกัด 2D: มุมระนาบหน้าตรงมี foreshortening สูงมาก ไม่สามารถวัดมุมงอข้อต่อแท้จริงได้
PUSHUP_FRONT_SHOULDER_DROP_RATIO = 0.22      # ไหล่ลดระดับเทียบความกว้างไหล่ (ค่าประมาณ ต้องปรับเทียบ)
PUSHUP_FRONT_ELBOW_FLARE_MAX_ANGLE = 75.0    # มุมกางศอกเทียบแนวลำตัวไม่ควรเกิน 75° (ค่าประมาณ ต้องปรับเทียบ)
PUSHUP_FRONT_ASYMMETRY_MAX_RATIO = 0.20      # ความไม่สมมาตรซ้ายขวาสูงสุด (ค่าประมาณ ต้องปรับเทียบ)

SQUAT_FRONT_VALGUS_RATIO_THRESHOLD = 0.80    # ระยะเข่า / ระยะข้อเท้า < 0.80 = เข่าแคบเข้า (Knee Valgus) (ค่าประมาณ ต้องปรับเทียบ)
SQUAT_FRONT_ASYMMETRY_MAX_RATIO = 0.20       # ความไม่สมมาตรซ้ายขวาสูงสุด (ค่าประมาณ ต้องปรับเทียบ)

# ------------------------------------------------------------------------------
# 5. Multi-Person Tracking & Locking Constants
# ------------------------------------------------------------------------------
TARGET_SELECTION_FRAMES = 25                 # วิเคราะห์เฟรมแรกๆ 15-30 เฟรมเพื่อเลือก ID เป้าหมาย
MAX_LOST_FRAMES = 15                         # หากเป้าหมายหายเกิน 15 เฟรม ให้พักการนับ
TRACKING_MIN_CONFIDENCE_RATIO = 0.50         # สัดส่วนเฟรมที่ติดตามได้ < 50% ให้แจ้งเตือน
WEIGHT_BBOX_AREA = 0.40                      # น้ำหนักขนาด bbox
WEIGHT_CENTER_PROXIMITY = 0.35               # น้ำหนักความใกล้กึ่งกลางเฟรม
WEIGHT_KEYPOINT_COMPLETENESS = 0.25          # น้ำหนักความครบถ้วนของ keypoint

# ------------------------------------------------------------------------------
# 6. Signal Filtering & Noise Reduction Settings
# ------------------------------------------------------------------------------
EMA_ALPHA = 0.35

# ------------------------------------------------------------------------------
# 7. Form Evaluation & Intensity Level Constants (Rule-Based System)
# ------------------------------------------------------------------------------
LEVEL_HIGH = "high"
LEVEL_MEDIUM = "medium"
LEVEL_LOW = "low"
LEVEL_INCORRECT = "incorrect"

# Incorrect Posture Thresholds (Evaluated first; triggers incorrect if violated)
TRUNK_ALIGNMENT_MIN_RATIO = 0.60         # Minimum frame ratio with proper trunk alignment (< 60% -> incorrect)
REP_PASS_MIN_RATIO = 0.50                # Minimum ratio of valid reps to total attempts (< 50% -> incorrect)

# Intensity Index Component Weights (Sum = 1.0)
WEIGHT_PACE = 0.40                       # 40% Weight for Pace (Reps Per Minute)
WEIGHT_COUNT = 0.30                      # 30% Weight for Rep Count
WEIGHT_DEPTH = 0.30                      # 30% Weight for Range of Motion / Depth

# Intensity Component Target References for Full Score (1.0)
TARGET_RPM_PUSHUP = 24.0                 # Target Pace for Push-up (24 reps/min = 1.0)
TARGET_RPM_SQUAT = 20.0                  # Target Pace for Squat (20 reps/min = 1.0)
TARGET_REP_COUNT = 15.0                  # Target Rep Count (15 reps = 1.0)
DEPTH_TARGET_ANGLE_PUSHUP = 70.0         # Deep Push-up Elbow Angle Target (70° = 1.0, 95° = 0.5)
DEPTH_TARGET_ANGLE_SQUAT = 70.0          # Deep Squat Knee Angle Target (Straub & Powers 2024: 70° = 1.0, 100° = 0.5)

# Classification Cutoffs
INTENSITY_THRESHOLD_HIGH = 0.70          # Index >= 0.70 -> high
INTENSITY_THRESHOLD_MEDIUM = 0.40        # Index >= 0.40 -> medium (below is low)
TRUNK_ALIGNMENT_HIGH_MIN_RATIO = 0.80    # Trunk alignment must be >= 80% for high, else downgraded to medium

# ------------------------------------------------------------------------------
# 8. Backend Static Video Retention & Disk Cleanup
# ------------------------------------------------------------------------------
STATIC_CLEANUP_MAX_FILES = 20            # เก็บวิดีโอ annotated ไม่เกิน 20 ไฟล์ล่าสุด
STATIC_CLEANUP_MAX_AGE_SECONDS = 86400   # 24 ชั่วโมง

