# ==============================================================================
# OpenCV Video Processor & Skeleton Overlay Renderer
# Tracks Locked Target, Auto-Detects Camera View, Computes Kinematics & Watermarks
# ==============================================================================

import os
import cv2
import numpy as np
import time
from collections import deque
from typing import Dict, Any, Tuple, Optional, List
from config import (
    STATIC_DIR, LEFT_SHOULDER, RIGHT_SHOULDER, LEFT_ELBOW, RIGHT_ELBOW,
    LEFT_WRIST, RIGHT_WRIST, LEFT_HIP, RIGHT_HIP, LEFT_KNEE, RIGHT_KNEE,
    LEFT_ANKLE, RIGHT_ANKLE, LEVEL_MEDIUM, LEVEL_LOW,
    VIEW_SIDE, VIEW_FRONT_BACK, VIEW_DIAGONAL,
    VIEW_SHOULDER_TORSO_RATIO_SIDE_MAX, VIEW_SHOULDER_TORSO_RATIO_FRONT_MIN,
    VIEW_SMOOTHING_WINDOW, STATIC_CLEANUP_MAX_FILES, STATIC_CLEANUP_MAX_AGE_SECONDS
)
from services.pose_detector import PoseDetector
from services.kinematics import (
    EmaFilter,
    calculate_angle_2d,
    calculate_spine_straightness,
    calculate_vertical_tilt,
    calculate_distance_2d,
    calculate_elbow_flare,
    calculate_valgus_ratio
)
from services.rep_counter import ExerciseRepCounter
from services.form_evaluator import FormEvaluator
from services.form_overlay import draw_skeleton_and_joints, draw_form_watermark_hud

def cleanup_static_videos(directory: str = STATIC_DIR, max_files: int = STATIC_CLEANUP_MAX_FILES, max_age: int = STATIC_CLEANUP_MAX_AGE_SECONDS):
    """Deletes older annotated mp4 files in static/ to prevent server disk overflow"""
    try:
        if not os.path.exists(directory):
            return
        now = time.time()
        files = []
        for f in os.listdir(directory):
            if f.startswith("annotated_") and f.endswith(".mp4"):
                full_path = os.path.join(directory, f)
                try:
                    stat = os.stat(full_path)
                    files.append((full_path, stat.st_mtime))
                except OSError:
                    pass

        # Sort by mtime descending (newest first)
        files.sort(key=lambda x: x[1], reverse=True)

        for i, (path, mtime) in enumerate(files):
            # If beyond file count limit or older than max_age
            if i >= max_files or (now - mtime) > max_age:
                try:
                    os.remove(path)
                    print(f"[Cleanup] Removed old annotated video: {os.path.basename(path)}")
                except OSError:
                    pass
    except Exception as e:
        print(f"[Cleanup] Error cleaning static videos: {e}")

class VideoProcessor:
    def __init__(self):
        self.pose_detector = PoseDetector()

    def process_video_file(
        self,
        input_video_path: str,
        exercise_mode: str,
        user_view_override: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Processes video frame-by-frame:
        1. Tracks and locks target subject (handles multi-person scenarios).
        2. Auto-detects camera view (side, front/back, diagonal) with temporal smoothing.
        3. Computes joint kinematics & normalized displacements.
        4. Evaluates rep count, pace, Straub & Powers (2024) depth, and biomechanics form.
        5. Renders annotated MP4 with skeleton and dynamic view-adaptive HUD watermarks.
        """
        cap = cv2.VideoCapture(input_video_path)
        if not cap.isOpened():
            raise ValueError("Cannot open input video file.")

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 640
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480
        fps = float(cap.get(cv2.CAP_PROP_FPS)) or 30.0

        # Output video setup
        timestamp = int(time.time())
        output_filename = f"annotated_{timestamp}.mp4"
        output_video_path = os.path.join(STATIC_DIR, output_filename)

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))

        # Reset states for new video session
        self.pose_detector.reset_tracker()
        ema_filter = EmaFilter()
        rep_counter = ExerciseRepCounter(exercise_mode)
        evaluator = FormEvaluator(exercise_mode)

        frame_count = 0
        detected_pose_frames = 0
        rep_frames: List[int] = []

        # Baseline vertical positions for displacement calculation
        initial_hip_y: Optional[float] = None
        initial_shoulder_y: Optional[float] = None

        # Camera view smoothing buffer
        view_ratio_window = deque(maxlen=VIEW_SMOOTHING_WINDOW)

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret or frame is None:
                break

            frame_count += 1

            # 1. Multi-Person Tracking & Subject Locking
            target_kps, target_box, target_id, is_multi_person, switched = self.pose_detector.process_frame(
                frame, frame_idx=frame_count
            )

            # Reset EMA filter if target was reacquired or switched
            if switched:
                ema_filter = EmaFilter()

            if target_kps is not None and len(target_kps) >= 17:
                detected_pose_frames += 1
                # Smooth keypoints using EMA filter
                kps = ema_filter.filter(target_kps)

                # Extract joint coordinates
                l_sh = (float(kps[LEFT_SHOULDER][0]), float(kps[LEFT_SHOULDER][1]))
                r_sh = (float(kps[RIGHT_SHOULDER][0]), float(kps[RIGHT_SHOULDER][1]))
                l_eb = (float(kps[LEFT_ELBOW][0]), float(kps[LEFT_ELBOW][1]))
                r_eb = (float(kps[RIGHT_ELBOW][0]), float(kps[RIGHT_ELBOW][1]))
                l_wr = (float(kps[LEFT_WRIST][0]), float(kps[LEFT_WRIST][1]))
                r_wr = (float(kps[RIGHT_WRIST][0]), float(kps[RIGHT_WRIST][1]))

                l_hp = (float(kps[LEFT_HIP][0]), float(kps[LEFT_HIP][1]))
                r_hp = (float(kps[RIGHT_HIP][0]), float(kps[RIGHT_HIP][1]))
                l_kn = (float(kps[LEFT_KNEE][0]), float(kps[LEFT_KNEE][1]))
                r_kn = (float(kps[RIGHT_KNEE][0]), float(kps[RIGHT_KNEE][1]))
                l_ak = (float(kps[LEFT_ANKLE][0]), float(kps[LEFT_ANKLE][1]))
                r_ak = (float(kps[RIGHT_ANKLE][0]), float(kps[RIGHT_ANKLE][1]))

                # 2. Camera View Auto-Detection 
                sh_width = calculate_distance_2d(l_sh, r_sh)
                mid_sh = ((l_sh[0] + r_sh[0]) / 2.0, (l_sh[1] + r_sh[1]) / 2.0)
                mid_hp = ((l_hp[0] + r_hp[0]) / 2.0, (l_hp[1] + r_hp[1]) / 2.0)
                torso_len = max(10.0, calculate_distance_2d(mid_sh, mid_hp))

                frame_ratio = sh_width / torso_len
                view_ratio_window.append(frame_ratio)
                smoothed_ratio = float(np.median(view_ratio_window))

                if user_view_override in (VIEW_SIDE, VIEW_FRONT_BACK, VIEW_DIAGONAL):
                    current_view = user_view_override
                else:
                    if smoothed_ratio <= VIEW_SHOULDER_TORSO_RATIO_SIDE_MAX:
                        current_view = VIEW_SIDE
                    elif smoothed_ratio >= VIEW_SHOULDER_TORSO_RATIO_FRONT_MIN:
                        current_view = VIEW_FRONT_BACK
                    else:
                        current_view = VIEW_DIAGONAL

                # Track vertical baselines
                if initial_hip_y is None:
                    initial_hip_y = mid_hp[1]
                if initial_shoulder_y is None:
                    initial_shoulder_y = mid_sh[1]

                # 3. View-Specific Biomechanics & Joint Kinematics
                has_conf = kps.shape[1] > 2
                is_pushup = "push" in exercise_mode.lower()

                # Left vs Right Confidence
                if is_pushup:
                    l_conf = float(kps[LEFT_SHOULDER][2] + kps[LEFT_ELBOW][2] + kps[LEFT_WRIST][2]) / 3.0 if has_conf else 1.0
                    r_conf = float(kps[RIGHT_SHOULDER][2] + kps[RIGHT_ELBOW][2] + kps[RIGHT_WRIST][2]) / 3.0 if has_conf else 1.0
                    l_angle = calculate_angle_2d(l_sh, l_eb, l_wr)
                    r_angle = calculate_angle_2d(r_sh, r_eb, r_wr)

                    # Front view metrics
                    flare_l = calculate_elbow_flare(l_sh, l_eb, l_hp)
                    flare_r = calculate_elbow_flare(r_sh, r_eb, r_hp)
                    front_metric = (flare_l + flare_r) / 2.0
                    asymmetry = abs(l_eb[1] - r_eb[1]) / max(1.0, sh_width)
                    disp = max(0.0, (mid_sh[1] - initial_shoulder_y) / max(1.0, sh_width))

                    # Side view spine angle (Shoulder - Hip - Ankle)
                    l_spine = calculate_spine_straightness(l_sh, l_hp, l_ak)
                    r_spine = calculate_spine_straightness(r_sh, r_hp, r_ak)
                    spine_angle = r_spine if r_conf > l_conf + 0.15 else l_spine
                    trunk_lean = calculate_vertical_tilt(l_sh if l_conf > r_conf else r_sh, l_hp if l_conf > r_conf else r_hp)

                    if current_view == VIEW_SIDE:
                        primary_angle = r_angle if r_conf > l_conf + 0.15 else (l_angle if l_conf > r_conf + 0.15 else min(l_angle, r_angle))
                        joint_pos = r_eb if (r_conf > l_conf + 0.15 or (abs(r_conf - l_conf) <= 0.15 and r_angle <= l_angle)) else l_eb
                    elif current_view == VIEW_FRONT_BACK:
                        primary_angle = (l_angle + r_angle) / 2.0
                        joint_pos = mid_sh
                    else:
                        primary_angle = (l_conf * l_angle + r_conf * r_angle) / max(1e-3, (l_conf + r_conf))
                        joint_pos = l_eb if l_conf >= r_conf else r_eb

                    trunk_metric_val = spine_angle
                    valgus_val = 1.0

                else:
                    # Squat Kinematics
                    l_conf = float(kps[LEFT_HIP][2] + kps[LEFT_KNEE][2] + kps[LEFT_ANKLE][2]) / 3.0 if has_conf else 1.0
                    r_conf = float(kps[RIGHT_HIP][2] + kps[RIGHT_KNEE][2] + kps[RIGHT_ANKLE][2]) / 3.0 if has_conf else 1.0
                    l_angle = calculate_angle_2d(l_hp, l_kn, l_ak)
                    r_angle = calculate_angle_2d(r_hp, r_kn, r_ak)

                    # Squat Trunk Lean Angle relative to vertical axis (ไหล่-สะโพก เทียบแนวดิ่ง)
                    # หมายเหตุ: แทนที่การวัดมุมสะโพก 140° เดิม เพื่อไม่ให้สควอทที่ถูกต้องติดแดง (ค่าประมาณ ต้องปรับเทียบ)
                    active_sh = r_sh if r_conf > l_conf + 0.15 else l_sh
                    active_hp = r_hp if r_conf > l_conf + 0.15 else l_hp
                    trunk_lean = calculate_vertical_tilt(active_sh, active_hp)

                    # Normalized hip drop displacement (delta_y / torso_length)
                    disp = max(0.0, (mid_hp[1] - initial_hip_y) / torso_len)

                    # Front view Knee Valgus & Asymmetry
                    valgus_val = calculate_valgus_ratio(l_kn, r_kn, l_ak, r_ak)
                    asymmetry = abs(l_kn[1] - r_kn[1]) / torso_len
                    front_metric = valgus_val

                    if current_view == VIEW_SIDE:
                        primary_angle = r_angle if r_conf > l_conf + 0.15 else (l_angle if l_conf > r_conf + 0.15 else min(l_angle, r_angle))
                        joint_pos = r_kn if (r_conf > l_conf + 0.15 or (abs(r_conf - l_conf) <= 0.15 and r_angle <= l_angle)) else l_kn
                    elif current_view == VIEW_FRONT_BACK:
                        primary_angle = (l_angle + r_angle) / 2.0
                        joint_pos = mid_hp
                    else:
                        primary_angle = (l_conf * l_angle + r_conf * r_angle) / max(1e-3, (l_conf + r_conf))
                        joint_pos = l_kn if l_conf >= r_conf else r_kn

                    spine_angle = 180.0 - trunk_lean
                    trunk_metric_val = trunk_lean

                # 4. Update Rep Counter & State Machine (Section 3 & Straub & Powers 2024)
                rep_data = rep_counter.update(
                    primary_angle=primary_angle,
                    normalized_displacement=disp,
                    view_mode=current_view
                )
                print(
                    f"[RepCounter] Frame {frame_count}: "
                    f"exercise={exercise_mode}, view={current_view}, "
                    f"angle={primary_angle:.1f} deg, displacement={disp:.3f}, "
                    f"state={rep_data['state']}, reps={rep_data['reps']}, "
                    f"shallow_reps={rep_data['shallow_reps']}, "
                    f"depth={rep_data['depth_level']}"
                )

                if rep_data.get("rep_added", False):
                    rep_frames.append(frame_count)

                # 5. Feed Frame Telemetry to Form Evaluator
                evaluator.process_frame_data(
                    primary_angle=primary_angle,
                    spine_angle=spine_angle,
                    trunk_lean=trunk_lean,
                    valgus=valgus_val,
                    elbow_flare=front_metric if is_pushup else 45.0,
                    asymmetry=asymmetry,
                    view_angle=current_view,
                    displacement=disp
                )

                # 6. Render Skeleton and View-Adaptive HUD
                draw_skeleton_and_joints(frame, kps)
                draw_form_watermark_hud(
                    frame=frame,
                    exercise_mode=exercise_mode,
                    view_mode=current_view,
                    reps=rep_data["reps"],
                    state=rep_data["state"],
                    depth_level=rep_data["depth_level"],
                    primary_angle=primary_angle,
                    joint_pos=joint_pos,
                    trunk_metric=trunk_metric_val,
                    front_metric=front_metric,
                    is_multi_person=is_multi_person
                )

            out.write(frame)

        cap.release()
        out.release()

        # Generate Evaluation & Intensity Level Report
        reps = rep_counter.rep_count
        shallow_reps = rep_counter.shallow_reps
        lowest_angle = rep_counter.lowest_angle if rep_counter.lowest_angle <= 180 else 90.0
        max_disp = rep_counter.max_displacement

        tracking_stats = self.pose_detector.get_tracking_stats()
        multi_person_detected = tracking_stats["multi_person_detected"]
        tracking_confidence = tracking_stats["tracking_confidence"]
        print(
            "[YOLO Summary] "
            f"frames={tracking_stats['yolo_inference_frames']}, "
            f"total_inference={tracking_stats['yolo_inference_seconds']:.3f} s, "
            f"average={tracking_stats['yolo_average_inference_ms']:.1f} ms/frame"
        )

        is_pushup = "push" in exercise_mode.lower()
        is_squat = "squat" in exercise_mode.lower()

        # Check if human body/pose was detected in video
        if detected_pose_frames < 5 or frame_count == 0:
            is_exercise_detected = False
            pose_confidence = int((detected_pose_frames / max(1, frame_count)) * 100)
            intensity_level = LEVEL_LOW
            reps_per_minute = 0.0
            depth_level = "shallow"
            view_angle = VIEW_SIDE
            view_confidence = 0
            fixes = [{
                "issue": "ไม่พบร่างกายในคลิปวิดีโอ",
                "detail": "ระบบไม่สามารถตรวจจับโครงร่างข้อต่อร่างกายที่สมบูรณ์ได้เพียงพอสำหรับการวิเคราะห์",
                "advice": "กรุณาจัดวางกล้องให้เห็นสรีระร่างกายเต็มตัวในระยะ 2-3 เมตร และตรวจสอบให้มีแสงสว่างเพียงพอ"
            }]
        elif not (is_pushup or is_squat):
            is_exercise_detected = True
            pose_confidence = int(min(100, max(70, (detected_pose_frames / max(1, frame_count)) * 100)))
            intensity_level = LEVEL_MEDIUM
            reps_per_minute = 0.0
            depth_level = "parallel"
            view_angle = VIEW_SIDE
            view_confidence = 80
            fixes = [{
                "issue": f"วิเคราะห์วิดีโอทั่วไป ({exercise_mode})",
                "detail": "ระบบ PC Backend ได้ประมวลผลวิดีโอและตรวจจับโครงร่างข้อต่อเสร็จสมบูรณ์",
                "advice": "ใช้ท่าวิดพื้นหรือสควอทสำหรับการวิเคราะห์ชีวกลศาสตร์และความเข้มข้นเชิงลึก"
            }]
        else:
            is_exercise_detected = True
            pose_confidence = int(min(100, max(80, (detected_pose_frames / max(1, frame_count)) * 100)))
            intensity_level, reps_per_minute, fixes, depth_level, view_angle, view_confidence = evaluator.generate_final_report(
                rep_count=reps,
                shallow_reps=shallow_reps,
                lowest_angle=lowest_angle,
                rep_frames=rep_frames,
                fps=fps
            )
        calories_burned = reps * (0.42 if is_pushup else 0.55)

        # Trigger cleanup of older static files
        cleanup_static_videos()

        return {
            "reps": reps,
            "calories_burned": round(calories_burned, 1),
            "shallow_reps_not_counted": shallow_reps,
            "intensity_level": intensity_level,
            "reps_per_minute": reps_per_minute,
            "lowest_angle_recorded": int(round(lowest_angle)),
            "total_frames_processed": frame_count,
            "is_exercise_detected": is_exercise_detected,
            "pose_confidence": pose_confidence,
            "multi_person_detected": multi_person_detected,
            "tracking_confidence": tracking_confidence,
            "depth_level": depth_level,
            "view_angle": view_angle,
            "view_confidence": view_confidence,
            "fixes": fixes,
            "annotated_video_url": f"/static/{output_filename}"
        }
