# ==============================================================================
# Rule-Based Biomechanics Form Evaluator & Intensity Engine
# Evaluates Joint Angles, Spine Posture, Pace, Count, and Depth against Standards
# Incorporates Straub & Powers (2024) Squat Depth and Multi-Camera Views
# ==============================================================================

from typing import List, Dict, Tuple, Any
import statistics

try:
    import numpy as np
    def calculate_median(values: List[float]) -> float:
        return float(np.median(values)) if len(values) > 0 else 0.0
except ImportError:
    def calculate_median(values: List[float]) -> float:
        return float(statistics.median(values)) if len(values) > 0 else 0.0

from config import (
    PUSHUP_ELBOW_DOWN_THRESHOLD,
    PUSHUP_BODY_MIN_ANGLE,
    SQUAT_KNEE_BOTTOM_THRESHOLD,
    SQUAT_TRUNK_LEAN_MAX_DEG,
    SQUAT_TRUNK_LEAN_WARN_DEG,
    DEPTH_QUARTER,
    DEPTH_HALF,
    DEPTH_PARALLEL,
    DEPTH_DEEP,
    LEVEL_HIGH,
    LEVEL_MEDIUM,
    LEVEL_LOW,
    LEVEL_INCORRECT,
    TRUNK_ALIGNMENT_MIN_RATIO,
    REP_PASS_MIN_RATIO,
    WEIGHT_PACE,
    WEIGHT_COUNT,
    WEIGHT_DEPTH,
    TARGET_RPM_PUSHUP,
    TARGET_RPM_SQUAT,
    TARGET_REP_COUNT,
    DEPTH_TARGET_ANGLE_PUSHUP,
    DEPTH_TARGET_ANGLE_SQUAT,
    INTENSITY_THRESHOLD_HIGH,
    INTENSITY_THRESHOLD_MEDIUM,
    TRUNK_ALIGNMENT_HIGH_MIN_RATIO,
    VIEW_SIDE,
    VIEW_FRONT_BACK,
    VIEW_DIAGONAL,
    PUSHUP_FRONT_ELBOW_FLARE_MAX_ANGLE,
    SQUAT_FRONT_VALGUS_RATIO_THRESHOLD
)

class FormEvaluator:
    def __init__(self, exercise_mode: str):
        self.exercise_mode = exercise_mode.lower()
        self.spine_angles: List[float] = []
        self.joint_angles: List[float] = []
        self.trunk_lean_angles: List[float] = []
        self.valgus_ratios: List[float] = []
        self.elbow_flares: List[float] = []
        self.asymmetry_ratios: List[float] = []
        self.view_samples: List[str] = []
        self.displacements: List[float] = []

    def process_frame_data(
        self,
        primary_angle: float,
        spine_angle: float,
        trunk_lean: float = 0.0,
        valgus: float = 1.0,
        elbow_flare: float = 45.0,
        asymmetry: float = 0.0,
        view_angle: str = VIEW_SIDE,
        displacement: float = 0.0
    ):
        """Accumulates frame joint kinematics data for biomechanics evaluation"""
        self.joint_angles.append(primary_angle)
        self.spine_angles.append(spine_angle)
        self.trunk_lean_angles.append(trunk_lean)
        self.valgus_ratios.append(valgus)
        self.elbow_flares.append(elbow_flare)
        self.asymmetry_ratios.append(asymmetry)
        self.view_samples.append(view_angle)
        self.displacements.append(displacement)

    def determine_dominant_view(self) -> Tuple[str, int]:
        """Calculates dominant camera view angle and confidence percentage"""
        if not self.view_samples:
            return VIEW_SIDE, 100

        counts = {
            VIEW_SIDE: self.view_samples.count(VIEW_SIDE),
            VIEW_FRONT_BACK: self.view_samples.count(VIEW_FRONT_BACK),
            VIEW_DIAGONAL: self.view_samples.count(VIEW_DIAGONAL)
        }
        dominant_view = max(counts.keys(), key=lambda k: counts[k])
        confidence = int(round((counts[dominant_view] / len(self.view_samples)) * 100))
        return dominant_view, confidence

    def classify_overall_depth(self, lowest_angle: float, max_disp: float) -> str:
        """
        Classifies overall depth according to Straub & Powers (2024) for squat:
        - Deep: Knee internal angle <= 70° (Flexion >= 110°)
        - Parallel: Knee internal angle 70°-90° (Flexion 90°-110°)
        - Half: Knee internal angle 90°-100° (Flexion 80°-90°)
        - Quarter: Knee internal angle 100°-135° (Flexion 45°-80°)
        """
        is_pushup = "push" in self.exercise_mode
        if is_pushup:
            if lowest_angle <= 70.0 or max_disp >= 0.32:
                return DEPTH_DEEP
            elif lowest_angle <= PUSHUP_ELBOW_DOWN_THRESHOLD or max_disp >= 0.22:
                return DEPTH_PARALLEL
            elif lowest_angle <= 120.0 or max_disp >= 0.12:
                return DEPTH_HALF
            else:
                return "shallow"
        else:
            if lowest_angle <= 70.0 or max_disp >= 0.35:
                return DEPTH_DEEP
            elif lowest_angle <= 90.0 or max_disp >= 0.27:
                return DEPTH_PARALLEL
            elif lowest_angle <= SQUAT_KNEE_BOTTOM_THRESHOLD or max_disp >= 0.20:
                return DEPTH_HALF
            elif lowest_angle <= 135.0 or max_disp >= 0.10:
                return DEPTH_QUARTER
            else:
                return "shallow"

    def generate_final_report(
        self,
        rep_count: int,
        shallow_reps: int,
        lowest_angle: float,
        rep_frames: List[int],
        fps: float
    ) -> Tuple[str, float, List[Dict[str, str]], str, str, int]:
        """
        Evaluates workout form and intensity level:
        1. Checks for 'incorrect' conditions:
           - Push-up: Spine/core alignment ratio < 60% OR valid reps ratio < 50%
           - Squat: Valid reps ratio < 50% OR excessive trunk forward lean (> 45° vertical lean)
                    OR severe knee valgus/asymmetry in front view
        2. Calculates Intensity Index (0.0 - 1.0): Pace (40%) + Count (30%) + Depth (30%)
        3. Returns (intensity_level, reps_per_minute, fixes, depth_level, view_angle, view_confidence)
        """
        fixes: List[Dict[str, str]] = []
        is_pushup = "push" in self.exercise_mode
        dominant_view, view_confidence = self.determine_dominant_view()
        max_displacement = max(self.displacements) if self.displacements else 0.0
        depth_level = self.classify_overall_depth(lowest_angle, max_displacement)

        # Multi-camera view approximation note for front/diagonal view
        # 2D perspective limitation disclaimer (MANDATORY)
        if dominant_view != VIEW_SIDE:
            view_label = "มุมหน้าตรง/หลัง" if dominant_view == VIEW_FRONT_BACK else "มุมเฉียง"
            fixes.append({
                "issue": f"ตรวจพบมุมกล้อง: {view_label} (ความเชื่อมั่น {view_confidence}%)",
                "detail": "ผลจากมุมหน้า/เฉียงเป็นค่าประมาณ เนื่องจากข้อจำกัดการย่อมุมในภาพ 2 มิติ (Foreshortening) แนะนำให้ถ่ายมุมด้านข้างเพื่อให้ได้ค่าชีวกลศาสตร์ที่แม่นยำที่สุด",
                "advice": "สำหรับคลิปถัดไป ให้ตั้งกล้องในระนาบด้านข้าง (Sagittal Plane) ขนานกับลำตัว"
            })

        # Case: No completed reps at all -> low level with camera guidance (not incorrect)
        if rep_count == 0:
            fixes.append({
                "issue": "ไม่พบการออกกำลังกายที่ครบรอบสมบูรณ์",
                "detail": "ระบบไม่สามารถนับรอบที่ผ่านเกณฑ์ได้ อาจเนื่องจากมุมกล้องหรือย่อตัวไม่ลึกพอ",
                "advice": "โปรดวางกล้องในระดับสายตาด้านข้างลำตัว ให้เห็นศีรษะถึงข้อเท้า และย่อตัวให้ลึกตามเกณฑ์"
            })
            if shallow_reps > 0:
                fixes.append({
                    "issue": f"พบการย่อตัวที่ไม่ครบรอบจำนวน {shallow_reps} ครั้ง",
                    "detail": "มีการย่อตัวแต่ยังไม่ถึงระยะต่ำสุดตามเกณฑ์ชีวกลศาสตร์",
                    "advice": "ย่อตัวลงให้ลึกขึ้นจนข้อศอก/ข้อเข่าหรือระยะสะโพกลดลงตามเกณฑ์ก่อนดันตัวกลับ"
                })
            return LEVEL_LOW, 0.0, fixes, depth_level, dominant_view, view_confidence

        # Calculate Valid Reps Ratio vs Total Attempts
        total_attempts = rep_count + shallow_reps
        rep_pass_ratio = (rep_count / total_attempts) if total_attempts > 0 else 1.0

        # Calculate Trunk / Spine Alignment Ratio
        # PUSH-UP: Checks straight line from shoulder-hip-ankle (>= 155°)
        # SQUAT: Checks trunk forward lean relative to vertical axis (<= 45.0°)
        # หมายเหตุ: สำหรับสควอท ยกเลิกการใช้มุมสะโพก 140° เดิมอย่างสิ้นเชิง เพื่อไม่ให้สควอทที่ถูกต้องติดแดง
        if is_pushup:
            if len(self.spine_angles) > 0:
                good_frames_count = sum(1 for a in self.spine_angles if a >= PUSHUP_BODY_MIN_ANGLE)
                trunk_good_ratio = good_frames_count / len(self.spine_angles)
            else:
                trunk_good_ratio = 1.0
        else:
            if len(self.trunk_lean_angles) > 0:
                # Good frames: trunk forward lean does not exceed SQUAT_TRUNK_LEAN_MAX_DEG (45°) (ค่าประมาณ ต้องปรับเทียบ)
                good_frames_count = sum(1 for lean in self.trunk_lean_angles if lean <= SQUAT_TRUNK_LEAN_MAX_DEG)
                trunk_good_ratio = good_frames_count / len(self.trunk_lean_angles)
            else:
                trunk_good_ratio = 1.0

        # Front view specific biomechanics checks
        excessive_valgus = False
        excessive_flare = False
        excessive_asymmetry = False

        if dominant_view == VIEW_FRONT_BACK:
            if not is_pushup and len(self.valgus_ratios) > 0:
                bad_valgus_count = sum(1 for v in self.valgus_ratios if v < SQUAT_FRONT_VALGUS_RATIO_THRESHOLD)
                excessive_valgus = (bad_valgus_count / len(self.valgus_ratios)) > 0.35

            if is_pushup and len(self.elbow_flares) > 0:
                bad_flare_count = sum(1 for f in self.elbow_flares if f > PUSHUP_FRONT_ELBOW_FLARE_MAX_ANGLE)
                excessive_flare = (bad_flare_count / len(self.elbow_flares)) > 0.40

            if len(self.asymmetry_ratios) > 0:
                bad_asymm_count = sum(1 for a in self.asymmetry_ratios if a > 0.22)
                excessive_asymmetry = (bad_asymm_count / len(self.asymmetry_ratios)) > 0.40

        # Calculate Pace (Reps Per Minute from median intervals of completed rep frames)
        safe_fps = fps if fps > 0 else 30.0
        intervals: List[float] = []
        if len(rep_frames) >= 2:
            for i in range(1, len(rep_frames)):
                diff_sec = (rep_frames[i] - rep_frames[i - 1]) / safe_fps
                if diff_sec > 0:
                    intervals.append(diff_sec)

        if len(intervals) > 0:
            median_interval = calculate_median(intervals)
            reps_per_minute = round(60.0 / median_interval, 1) if median_interval > 0 else 0.0
        else:
            reps_per_minute = 0.0

        # ----------------------------------------------------------------------
        # 1. Rule Check: Incorrect Posture (Always evaluated first)
        # ----------------------------------------------------------------------
        is_trunk_bad = trunk_good_ratio < TRUNK_ALIGNMENT_MIN_RATIO
        is_rep_ratio_bad = rep_pass_ratio < REP_PASS_MIN_RATIO
        is_valgus_bad = excessive_valgus and (dominant_view == VIEW_FRONT_BACK)

        if is_trunk_bad or is_rep_ratio_bad or is_valgus_bad:
            incorrect_fixes: List[Dict[str, str]] = []
            # Insert root cause explanation as the FIRST fix
            if is_trunk_bad:
                if is_pushup:
                    incorrect_fixes.append({
                        "issue": "ผิดท่า: แนวกระดูกสันหลังหรือลำตัวหย่อนคล้อย (Spine Sagging)",
                        "detail": f"สัดส่วนเวลาที่รักษาแนวลำตัวตรงอยู่ที่ {int(round(trunk_good_ratio * 100))}% (เกณฑ์ขั้นต่ำ {int(round(TRUNK_ALIGNMENT_MIN_RATIO * 100))}%)",
                        "advice": "เกร็งกล้ามเนื้อแกนกลางลำตัว (Core) และสะโพก เพื่อรักษาแนวกระดูกสันหลังให้อยู่ในระนาบ 155°-185° ป้องกันการบาดเจ็บหลังส่วนล่าง"
                    })
                else:
                    incorrect_fixes.append({
                        "issue": "ผิดท่า: ลำตัวเอนไปข้างหน้ามากเกินไปตลอดช่วงย่อ (Excessive Forward Trunk Lean)",
                        "detail": f"สัดส่วนเวลาที่ควบคุมการเอนของลำตัวอยู่ในเกณฑ์ได้เพียง {int(round(trunk_good_ratio * 100))}% (เกณฑ์ขั้นต่ำ {int(round(TRUNK_ALIGNMENT_MIN_RATIO * 100))}%) โดยพบมุมเอนเกิน {int(SQUAT_TRUNK_LEAN_MAX_DEG)}°",
                        "advice": "เปิดหน้าอก ดันสะโพกไปด้านหลัง และรักษาแนวกระดูกสันหลังให้มั่นคง ไม่ก้มพับลำตัวไปข้างหน้าเกินไปขณะย่อตัว"
                    })

            if is_rep_ratio_bad:
                incorrect_fixes.append({
                    "issue": "ผิดท่า: สัดส่วนรอบที่ผ่านเกณฑ์ต่ำเกินไป (Incomplete ROM Dominance)",
                    "detail": f"ทำผ่านเกณฑ์เพียง {int(round(rep_pass_ratio * 100))}% (สำเร็จ {rep_count} ครั้ง จากที่พยายาม {total_attempts} ครั้ง)",
                    "advice": "ลดความเร็วลง และเน้นการเคลื่อนไหวให้ครบรอบอย่างมีคุณภาพ ย่อตัวให้ลึกถึงเกณฑ์ก่อนดันตัวขึ้น"
                })

            if is_valgus_bad:
                incorrect_fixes.append({
                    "issue": "ผิดท่า: หัวเข่าบิดชิดเข้าด้านในขณะย่อ (Knee Valgus)",
                    "detail": "พบภาวะหัวเข่าทั้งสองข้างยุบเข้าด้านในขณะย่อตัว ซึ่งเพิ่มแรงเค้นต่อเอ็นไขว้หน้า (ACL)",
                    "advice": "ดันหัวเข่าออกตามแนวเดียวกับปลายนิ้วเท้าขณะย่อตัวและดันตัวขึ้น"
                })

            # Prepend root cause to fixes so it is ALWAYS index 0
            final_fixes = incorrect_fixes + fixes
            return LEVEL_INCORRECT, reps_per_minute, final_fixes, depth_level, dominant_view, view_confidence

        # ----------------------------------------------------------------------
        # 2. Calculate Intensity Index (0.0 - 1.0)
        # ----------------------------------------------------------------------
        target_rpm = TARGET_RPM_PUSHUP if is_pushup else TARGET_RPM_SQUAT
        pace_score = min(1.0, reps_per_minute / target_rpm) if target_rpm > 0 else 0.0
        count_score = min(1.0, rep_count / TARGET_REP_COUNT)

        # Depth score: ผ่านเกณฑ์ = 0.5, ลึกถึงมุมเป้าหมาย = 1.0 (ศอก 70°, เข่า 80°)
        pass_threshold = PUSHUP_ELBOW_DOWN_THRESHOLD if is_pushup else SQUAT_KNEE_BOTTOM_THRESHOLD
        target_angle = 70.0 if is_pushup else 80.0
        if lowest_angle <= target_angle:
            depth_score = 1.0
        elif lowest_angle <= pass_threshold:
            depth_score = 0.5 + 0.5 * ((pass_threshold - lowest_angle) / (pass_threshold - target_angle))
        else:
            # Below pass threshold
            depth_score = max(0.0, 0.5 - ((lowest_angle - pass_threshold) / 30.0) * 0.5)

        intensity_index = (WEIGHT_PACE * pace_score) + (WEIGHT_COUNT * count_score) + (WEIGHT_DEPTH * depth_score)

        # ----------------------------------------------------------------------
        # 3. Classify Intensity Level
        # ----------------------------------------------------------------------
        if intensity_index >= INTENSITY_THRESHOLD_HIGH:
            intensity_level = LEVEL_HIGH
        elif intensity_index >= INTENSITY_THRESHOLD_MEDIUM:
            intensity_level = LEVEL_MEDIUM
        else:
            intensity_level = LEVEL_LOW

        # Downgrade rule: If high but trunk stability is below 80%, downgrade to medium
        if intensity_level == LEVEL_HIGH and trunk_good_ratio < TRUNK_ALIGNMENT_HIGH_MIN_RATIO:
            intensity_level = LEVEL_MEDIUM
            fixes.append({
                "issue": "ปรับลดระดับความเข้มข้นเป็นปานกลาง (Form Stability)",
                "detail": f"จังหวะและจำนวนครั้งอยู่ในเกณฑ์สูง แต่แนวลำตัวตรงไม่ถึง 80% (ได้ {int(round(trunk_good_ratio * 100))}%)",
                "advice": "เพิ่มการเกร็งแกนกลางลำตัวเพื่อรักษาความเสถียรของสรีระให้สมบูรณ์ตลอดการฝึก"
            })

        # Add helpful biomechanics feedback
        if excessive_flare:
            fixes.append({
                "issue": "ข้อศอกกางออกด้านข้างมากเกินไป (Excessive Elbow Flare)",
                "detail": f"พบมุมกางข้อศอกเกิน {int(PUSHUP_FRONT_ELBOW_FLARE_MAX_ANGLE)}° ในระนาบหน้าตรง อาจเสี่ยงต่อการเจ็บหัวไหล่",
                "advice": "เก็บข้อศอกให้ชิดลำตัวทำมุมประมาณ 45°-60° กับแนวกระดูกสันหลัง (รูปทรงลูกศร Arrowhead)"
            })

        if excessive_asymmetry:
            fixes.append({
                "issue": "ความสมดุลซ้าย-ขวาไม่สม่ำเสมอ (Asymmetrical Loading)",
                "detail": "พบการเอียงตัวหรือลงน้ำหนักไม่เท่ากันระหว่างฝั่งซ้ายและขวา",
                "advice": "กระจายน้ำหนักลงสู่ขาทั้งสองข้างหรือมือทั้งสองข้างให้เท่ากันอย่างสมดุล"
            })

        if shallow_reps > 0:
            fixes.append({
                "issue": f"พบการย่อตัวที่ไม่ครบรอบจำนวน {shallow_reps} ครั้ง",
                "detail": f"ระดับความลึกโดยรวมอยู่ในระดับ '{depth_level}' มีบางรอบที่ย่อตัวไม่ถึงเกณฑ์",
                "advice": "เน้นควบคุมระยะการเคลื่อนไหว (ROM) ให้สม่ำเสมอทุกรอบ ย่อให้ถึงระดับต้นขาขนานพื้นหรือลึกกว่า"
            })

        if len(fixes) == 0:
            depth_desc = "ลึกสมบูรณ์ (Deep/Parallel)" if depth_level in (DEPTH_DEEP, DEPTH_PARALLEL) else f"ระดับ {depth_level}"
            fixes.append({
                "issue": "ฟอร์มการออกกำลังกายยอดเยี่ยม (Excellent Biomechanics Form)",
                "detail": f"แนวกระดูกสันหลัง จังหวะการเคลื่อนไหว และความลึก ({depth_desc}) ผ่านเกณฑ์มาตรฐานชีวกลศาสตร์สากล",
                "advice": "รักษาฟอร์มการเล่นและระดับความเข้มข้นนี้ในการฝึกซ้อมอย่างต่อเนื่อง"
            })

        return intensity_level, reps_per_minute, fixes, depth_level, dominant_view, view_confidence
