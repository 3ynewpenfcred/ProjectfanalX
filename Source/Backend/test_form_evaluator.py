# ==============================================================================
# Unit Tests for Rule-Based Intensity Evaluator & Biomechanics Standards
# ==============================================================================

from services.form_evaluator import FormEvaluator
from config import LEVEL_HIGH, LEVEL_MEDIUM, LEVEL_LOW, LEVEL_INCORRECT

def run_tests():
    test_results = []
    print("Running FormEvaluator & Intensity Tests...")

    # Test 1: Push-up Fast / Deep / High Reps -> HIGH
    evaluator1 = FormEvaluator("pushup")
    for _ in range(100):
        evaluator1.process_frame_data(70.0, 175.0) # spine >= 155 is good (100% good)
    # 15 reps, interval = 2.4s (25 rpm), fps = 30 -> 72 frames per rep
    rep_frames1 = [int(72 * (i + 1)) for i in range(15)]
    level1, rpm1, fixes1, depth1, view1, conf1 = evaluator1.generate_final_report(
        rep_count=15, shallow_reps=0, lowest_angle=68.0, rep_frames=rep_frames1, fps=30.0
    )
    assert level1 == LEVEL_HIGH, f"Test 1 failed: expected high, got {level1}"
    test_results.append(("Push-up Fast/Deep/15 Reps", level1, rpm1))

    # Test 2: Push-up Moderate -> MEDIUM
    evaluator2 = FormEvaluator("pushup")
    for _ in range(100):
        evaluator2.process_frame_data(85.0, 170.0) # 100% good spine
    # 8 reps, interval = 3.75s (16 rpm), fps = 30 -> 112 frames per rep
    rep_frames2 = [int(112 * (i + 1)) for i in range(8)]
    level2, rpm2, fixes2, depth2, view2, conf2 = evaluator2.generate_final_report(
        rep_count=8, shallow_reps=1, lowest_angle=85.0, rep_frames=rep_frames2, fps=30.0
    )
    assert level2 == LEVEL_MEDIUM, f"Test 2 failed: expected medium, got {level2}"
    test_results.append(("Push-up Moderate (8 reps)", level2, rpm2))

    # Test 3: Push-up Low Pace / Count -> LOW
    evaluator3 = FormEvaluator("pushup")
    for _ in range(100):
        evaluator3.process_frame_data(93.0, 165.0) # 100% good spine
    # 3 reps, interval = 7.5s (8 rpm), fps = 30 -> 225 frames per rep
    rep_frames3 = [int(225 * (i + 1)) for i in range(3)]
    level3, rpm3, fixes3, depth3, view3, conf3 = evaluator3.generate_final_report(
        rep_count=3, shallow_reps=0, lowest_angle=92.0, rep_frames=rep_frames3, fps=30.0
    )
    assert level3 == LEVEL_LOW, f"Test 3 failed: expected low, got {level3}"
    test_results.append(("Push-up Slow/Few Reps", level3, rpm3))

    # Test 4: Push-up Sagging Spine throughout video (< 60% good) -> INCORRECT
    evaluator4 = FormEvaluator("pushup")
    # 30 frames good (170°), 70 frames bad (140° < 155°) -> 30% good (< 60%)
    for _ in range(30):
        evaluator4.process_frame_data(70.0, 170.0)
    for _ in range(70):
        evaluator4.process_frame_data(70.0, 140.0)
    rep_frames4 = [int(72 * (i + 1)) for i in range(10)]
    level4, rpm4, fixes4, depth4, view4, conf4 = evaluator4.generate_final_report(
        rep_count=10, shallow_reps=0, lowest_angle=70.0, rep_frames=rep_frames4, fps=30.0
    )
    assert level4 == LEVEL_INCORRECT, f"Test 4 failed: expected incorrect, got {level4}"
    assert "ผิดท่า" in fixes4[0]["issue"], "Test 4 first fix should explain reason"
    test_results.append(("Push-up Sagging Spine (<60%)", level4, rpm4))

    # Test 5: Push-up Incomplete Reps > 50% (3 valid, 5 shallow -> 37.5% < 50%) -> INCORRECT
    evaluator5 = FormEvaluator("pushup")
    for _ in range(100):
        evaluator5.process_frame_data(70.0, 175.0)
    rep_frames5 = [int(72 * (i + 1)) for i in range(3)]
    level5, rpm5, fixes5, depth5, view5, conf5 = evaluator5.generate_final_report(
        rep_count=3, shallow_reps=5, lowest_angle=70.0, rep_frames=rep_frames5, fps=30.0
    )
    assert level5 == LEVEL_INCORRECT, f"Test 5 failed: expected incorrect, got {level5}"
    assert "ผิดท่า" in fixes5[0]["issue"], "Test 5 first fix should explain reason"
    test_results.append(("Push-up High Shallow Reps (>50%)", level5, rpm5))

    # Test 6: High Index Downgraded to Medium due to Spine (70% good: >=60% but <80%) -> MEDIUM
    evaluator6 = FormEvaluator("pushup")
    # 70 frames good (175°), 30 frames bad (145°) -> 70% good (between 60% and 80%)
    for _ in range(70):
        evaluator6.process_frame_data(70.0, 175.0)
    for _ in range(30):
        evaluator6.process_frame_data(70.0, 145.0)
    rep_frames6 = [int(72 * (i + 1)) for i in range(15)]
    level6, rpm6, fixes6, depth6, view6, conf6 = evaluator6.generate_final_report(
        rep_count=15, shallow_reps=0, lowest_angle=68.0, rep_frames=rep_frames6, fps=30.0
    )
    assert level6 == LEVEL_MEDIUM, f"Test 6 failed: expected medium (downgraded), got {level6}"
    test_results.append(("Push-up High Index Downgraded (<80% spine)", level6, rpm6))

    # Test 7: Squat Fast / Deep / High Reps -> HIGH
    evaluator7 = FormEvaluator("squat")
    for _ in range(100):
        evaluator7.process_frame_data(78.0, 160.0) # spine >= 140 is good
    # 15 reps, interval = 2.8s (~21.4 rpm), fps = 30 -> 84 frames per rep
    rep_frames7 = [int(84 * (i + 1)) for i in range(15)]
    level7, rpm7, fixes7, depth7, view7, conf7 = evaluator7.generate_final_report(
        rep_count=15, shallow_reps=0, lowest_angle=78.0, rep_frames=rep_frames7, fps=30.0
    )
    assert level7 == LEVEL_HIGH, f"Test 7 failed: expected high, got {level7}"
    test_results.append(("Squat Fast/Deep/15 Reps", level7, rpm7))

    # Test 8: Squat Moderate -> MEDIUM
    evaluator8 = FormEvaluator("squat")
    for _ in range(100):
        evaluator8.process_frame_data(88.0, 155.0)
    # 8 reps, interval = 4.5s (13.3 rpm), fps = 30 -> 135 frames per rep
    rep_frames8 = [int(135 * (i + 1)) for i in range(8)]
    level8, rpm8, fixes8, depth8, view8, conf8 = evaluator8.generate_final_report(
        rep_count=8, shallow_reps=1, lowest_angle=88.0, rep_frames=rep_frames8, fps=30.0
    )
    assert level8 == LEVEL_MEDIUM, f"Test 8 failed: expected medium, got {level8}"
    test_results.append(("Squat Moderate (8 reps)", level8, rpm8))

    # Test 9: Squat Low -> LOW
    evaluator9 = FormEvaluator("squat")
    for _ in range(100):
        evaluator9.process_frame_data(98.0, 150.0)
    # 2 reps, interval = 8.0s (7.5 rpm), fps = 30 -> 240 frames per rep
    rep_frames9 = [int(240 * (i + 1)) for i in range(2)]
    level9, rpm9, fixes9, depth9, view9, conf9 = evaluator9.generate_final_report(
        rep_count=2, shallow_reps=0, lowest_angle=98.0, rep_frames=rep_frames9, fps=30.0
    )
    assert level9 == LEVEL_LOW, f"Test 9 failed: expected low, got {level9}"
    test_results.append(("Squat Slow/Few Reps", level9, rpm9))

    # Test 10: 0 Completed Reps -> LOW with Camera Guidance (NOT incorrect)
    evaluator10 = FormEvaluator("pushup")
    for _ in range(100):
        evaluator10.process_frame_data(120.0, 130.0) # even bad form
    level10, rpm10, fixes10, depth10, view10, conf10 = evaluator10.generate_final_report(
        rep_count=0, shallow_reps=2, lowest_angle=110.0, rep_frames=[], fps=30.0
    )
    assert level10 == LEVEL_LOW, f"Test 10 failed: expected low, got {level10}"
    assert "กล้อง" in fixes10[0]["advice"] or "กล้อง" in fixes10[0]["detail"], "Test 10 must provide camera advice"
    test_results.append(("Zero Completed Reps", level10, rpm10))

    print("=== All 10 Test Cases Passed Successfully ===")
    for name, lvl, rpm in test_results:
        print(f"  ✓ {name}: Level={lvl}, RPM={rpm}")

if __name__ == "__main__":
    run_tests()
