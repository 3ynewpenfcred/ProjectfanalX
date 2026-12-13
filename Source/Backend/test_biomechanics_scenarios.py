# ==============================================================================
# Biomechanics Test Suite: Tests Target Locking, Squat Biomechanics, & 3 Views
# ==============================================================================

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__))))

from config import (
    LEVEL_HIGH, LEVEL_MEDIUM, LEVEL_LOW, LEVEL_INCORRECT,
    VIEW_SIDE, VIEW_FRONT_BACK, VIEW_DIAGONAL,
    DEPTH_DEEP, DEPTH_PARALLEL, DEPTH_HALF, DEPTH_QUARTER
)
from services.form_evaluator import FormEvaluator
from services.rep_counter import ExerciseRepCounter
from services.kinematics import calculate_vertical_tilt, calculate_elbow_flare, calculate_valgus_ratio

def test_squat_correct_deep():
    """Test Case 1: Correct deep squat (Straub & Powers 2024) must NOT trigger incorrect"""
    evaluator = FormEvaluator("squat")
    counter = ExerciseRepCounter("squat")

    # Deep squat: knee internal angle drops to 65° (flexion 115°), trunk leans 32° from vertical
    for frame in range(120):
        # Rep movement cycle
        cycle = frame % 30
        if cycle < 15:
            knee_angle = 170.0 - (cycle / 15.0) * 105.0 # down to 65°
            trunk_lean = 10.0 + (cycle / 15.0) * 22.0  # lean up to 32°
            disp = (cycle / 15.0) * 0.36
        else:
            knee_angle = 65.0 + ((cycle - 15) / 15.0) * 105.0 # back to 170°
            trunk_lean = 32.0 - ((cycle - 15) / 15.0) * 22.0
            disp = 0.36 - ((cycle - 15) / 15.0) * 0.36

        rep_data = counter.update(knee_angle, disp, VIEW_SIDE)
        evaluator.process_frame_data(
            primary_angle=knee_angle,
            spine_angle=180.0 - trunk_lean,
            trunk_lean=trunk_lean,
            valgus=1.0,
            view_angle=VIEW_SIDE,
            displacement=disp
        )

    assert counter.rep_count >= 3, f"Expected at least 3 reps, got {counter.rep_count}"
    assert counter.classify_depth(counter.lowest_angle, counter.max_displacement) == DEPTH_DEEP

    level, rpm, fixes, depth, view, conf = evaluator.generate_final_report(
        rep_count=counter.rep_count,
        shallow_reps=counter.shallow_reps,
        lowest_angle=counter.lowest_angle,
        rep_frames=[30, 60, 90, 120],
        fps=30.0
    )

    print(f"✅ [Test 1] Correct Deep Squat: level={level}, depth={depth}, rpm={rpm}")
    assert level != LEVEL_INCORRECT, f"Correct deep squat must NOT be incorrect! Got {level}"
    assert depth == DEPTH_DEEP, f"Expected deep depth, got {depth}"

def test_squat_excessive_trunk_lean():
    """Test Case 2: Squat with excessive forward lean (> 45° from vertical) -> incorrect"""
    evaluator = FormEvaluator("squat")
    # Simulate excessive trunk lean: trunk leans 55° from vertical
    for _ in range(60):
        evaluator.process_frame_data(
            primary_angle=80.0,
            spine_angle=125.0,
            trunk_lean=55.0, # Excessive lean!
            valgus=1.0,
            view_angle=VIEW_SIDE,
            displacement=0.30
        )

    level, rpm, fixes, depth, view, conf = evaluator.generate_final_report(
        rep_count=5,
        shallow_reps=0,
        lowest_angle=80.0,
        rep_frames=[15, 30, 45, 60],
        fps=30.0
    )
    print(f"✅ [Test 2] Excessive Trunk Lean: level={level}, first_fix={fixes[0]['issue']}")
    assert level == LEVEL_INCORRECT, f"Expected incorrect for excessive lean, got {level}"
    assert "เอนไปข้างหน้า" in fixes[0]["issue"]

def test_squat_front_valgus():
    """Test Case 3: Squat in front view with severe knee valgus -> incorrect"""
    evaluator = FormEvaluator("squat")
    for _ in range(60):
        evaluator.process_frame_data(
            primary_angle=80.0,
            spine_angle=170.0,
            trunk_lean=20.0,
            valgus=0.65, # Severe valgus (< 0.80)
            view_angle=VIEW_FRONT_BACK,
            displacement=0.30
        )

    level, rpm, fixes, depth, view, conf = evaluator.generate_final_report(
        rep_count=5,
        shallow_reps=0,
        lowest_angle=80.0,
        rep_frames=[15, 30, 45, 60],
        fps=30.0
    )
    print(f"✅ [Test 3] Squat Front View Valgus: level={level}, first_fix={fixes[0]['issue']}")
    assert level == LEVEL_INCORRECT, f"Expected incorrect for knee valgus, got {level}"
    assert "หัวเข่าบิดชิด" in fixes[0]["issue"]

def test_pushup_views():
    """Test Case 4: Push-up in front view and side view"""
    # Front view with normal elbow flare
    evaluator_front = FormEvaluator("pushup")
    for _ in range(60):
        evaluator_front.process_frame_data(
            primary_angle=90.0,
            spine_angle=175.0,
            trunk_lean=10.0,
            valgus=1.0,
            elbow_flare=50.0, # Ideal flare (35-65°)
            asymmetry=0.05,
            view_angle=VIEW_FRONT_BACK,
            displacement=0.25
        )

    level, rpm, fixes, depth, view, conf = evaluator_front.generate_final_report(
        rep_count=10,
        shallow_reps=0,
        lowest_angle=90.0,
        rep_frames=[12, 24, 36, 48, 60],
        fps=30.0
    )
    print(f"✅ [Test 4A] Pushup Front View: level={level}, view={view}, depth={depth}")
    assert view == VIEW_FRONT_BACK
    assert any("ตรวจพบมุมกล้อง" in f["issue"] for f in fixes), "Front view must include 2D limitation disclaimer"

    # Side view
    evaluator_side = FormEvaluator("pushup")
    for _ in range(60):
        evaluator_side.process_frame_data(
            primary_angle=85.0,
            spine_angle=175.0,
            trunk_lean=10.0,
            valgus=1.0,
            elbow_flare=50.0,
            asymmetry=0.05,
            view_angle=VIEW_SIDE,
            displacement=0.25
        )

    level_side, _, fixes_side, depth_side, view_side, _ = evaluator_side.generate_final_report(
        rep_count=12,
        shallow_reps=0,
        lowest_angle=85.0,
        rep_frames=[12, 24, 36, 48, 60],
        fps=30.0
    )
    print(f"✅ [Test 4B] Pushup Side View: level={level_side}, view={view_side}")
    assert view_side == VIEW_SIDE
    assert level_side in (LEVEL_HIGH, LEVEL_MEDIUM)

if __name__ == "__main__":
    print("🧪 Running Biomechanics Tests...")
    test_squat_correct_deep()
    test_squat_excessive_trunk_lean()
    test_squat_front_valgus()
    test_pushup_views()
    print("🎉 All 4 Biomechanics Scenarios Passed Successfully!")
