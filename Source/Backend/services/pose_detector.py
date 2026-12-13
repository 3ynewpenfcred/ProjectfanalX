import os
import math
import time
from typing import Tuple, Optional, List, Dict, Any

try:
    import cv2
except ImportError:
    cv2 = None

try:
    import numpy as np
except ImportError:
    np = None

from config import (
    YOLO_MODEL_NAME,
    TARGET_SELECTION_FRAMES,
    MAX_LOST_FRAMES,
    WEIGHT_BBOX_AREA,
    WEIGHT_CENTER_PROXIMITY,
    WEIGHT_KEYPOINT_COMPLETENESS
)

class PoseDetector:
    def __init__(self, model_path: str = YOLO_MODEL_NAME):
        self.model = None
        self.use_yolo = False

        try:
            from ultralytics import YOLO
            self.model = YOLO(model_path)
            self.use_yolo = True
            print(f"[PoseDetector] Loaded YOLO Pose model: {model_path}")
        except Exception as e:
            print(f"[PoseDetector] Error: Failed to load YOLO Pose model ({e}).")
            raise RuntimeError(f"ไม่สามารถโหลดโมเดล YOLO Pose ได้: {e}")

        self.reset_tracker()

    def reset_tracker(self):
        """Resets tracker state for a new video session"""
        self.target_id: Optional[int] = None
        self.target_locked = False
        self.last_target_bbox: Optional[np.ndarray] = None
        self.last_target_kps: Optional[np.ndarray] = None
        self.lost_frames_count = 0
        self.candidate_scores: Dict[int, float] = {}
        self.candidate_appearances: Dict[int, int] = {}
        self.candidate_last_kps: Dict[int, np.ndarray] = {}
        self.candidate_last_bbox: Dict[int, np.ndarray] = {}
        self.multi_person_detected_in_video = False
        self.total_frames_processed = 0
        self.frames_target_tracked = 0
        self.yolo_inference_frames = 0
        self.yolo_inference_seconds = 0.0

    def process_frame(
        self,
        frame: Any,
        frame_idx: int = 0
    ) -> Tuple[Optional[Any], Optional[Any], Optional[int], bool, bool]:
        """
        Runs Pose Estimation and Target Tracking on a single OpenCV BGR frame.
        Returns:
            target_kps: np.ndarray (17, 3) or None
            target_bbox: np.ndarray [x1, y1, x2, y2] or None
            target_id: int or None
            is_multi_person: bool (true if > 1 person in this frame)
            switched_or_reacquired: bool (true if target reacquired after being lost)
        """
        self.total_frames_processed += 1
        if not self.use_yolo or self.model is None:
            return None, None, None, False, False

        h, w = frame.shape[:2]
        img_center = (w / 2.0, h / 2.0)
        max_dist = math.hypot(w / 2.0, h / 2.0)

        all_kps: List[np.ndarray] = []
        all_boxes: List[np.ndarray] = []
        all_ids: List[int] = []

        inference_started = time.perf_counter()
        try:
            # Try tracking with ByteTrack first for persistent IDs
            try:
                results = self.model.track(frame, persist=True, tracker="bytetrack.yaml", verbose=False)
            except Exception:
                # Fallback to standard inference
                results = self.model(frame, verbose=False)

            if len(results) > 0 and results[0].keypoints is not None:
                res = results[0]
                kps_data = res.keypoints.data.cpu().numpy()
                boxes_data = res.boxes.xyxy.cpu().numpy() if res.boxes is not None else []
                track_ids = []
                if res.boxes is not None and res.boxes.id is not None:
                    track_ids = res.boxes.id.int().cpu().tolist()
                else:
                    track_ids = list(range(len(kps_data)))

                for i in range(len(kps_data)):
                    all_kps.append(kps_data[i])
                    box = boxes_data[i] if i < len(boxes_data) else np.array([0, 0, w, h])
                    all_boxes.append(box)
                    t_id = track_ids[i] if i < len(track_ids) else i
                    all_ids.append(t_id)

        except Exception as e:
            inference_seconds = time.perf_counter() - inference_started
            self._record_inference_time(inference_seconds)
            print(
                f"[YOLO] Frame {frame_idx}: "
                f"inference={inference_seconds * 1000:.1f} ms, status=error"
            )
            print(f"[PoseDetector] Inference error: {e}")
            return None, None, None, False, False

        inference_seconds = time.perf_counter() - inference_started
        self._record_inference_time(inference_seconds)
        num_people = len(all_kps)
        print(
            f"[YOLO] Frame {frame_idx}: "
            f"inference={inference_seconds * 1000:.1f} ms, people={num_people}"
        )
        is_multi_person = num_people > 1
        if is_multi_person:
            self.multi_person_detected_in_video = True

        if num_people == 0:
            self.lost_frames_count += 1
            return None, None, None, False, False

        # Phase 1: Target Selection Window (first TARGET_SELECTION_FRAMES frames)
        if not self.target_locked and frame_idx < TARGET_SELECTION_FRAMES:
            for i, (kp, box, t_id) in enumerate(zip(all_kps, all_boxes, all_ids)):
                bw = max(1.0, float(box[2] - box[0]))
                bh = max(1.0, float(box[3] - box[1]))
                area_ratio = min(1.0, (bw * bh) / float(w * h))

                bcx = (box[0] + box[2]) / 2.0
                bcy = (box[1] + box[3]) / 2.0
                dist_center = math.hypot(bcx - img_center[0], bcy - img_center[1])
                center_score = max(0.0, 1.0 - (dist_center / max_dist))

                conf_scores = kp[:, 2] if kp.shape[1] > 2 else np.ones(len(kp))
                completeness = float(np.sum(conf_scores > 0.35)) / 17.0

                frame_score = (
                    WEIGHT_BBOX_AREA * area_ratio +
                    WEIGHT_CENTER_PROXIMITY * center_score +
                    WEIGHT_KEYPOINT_COMPLETENESS * completeness
                )

                self.candidate_scores[t_id] = self.candidate_scores.get(t_id, 0.0) + frame_score
                self.candidate_appearances[t_id] = self.candidate_appearances.get(t_id, 0) + 1
                self.candidate_last_kps[t_id] = kp
                self.candidate_last_bbox[t_id] = box

            # Best candidate so far
            best_id = max(self.candidate_scores.keys(), key=lambda k: self.candidate_scores[k])
            # If we've reached the selection frame count or if only 1 person consistently seen
            if frame_idx >= TARGET_SELECTION_FRAMES - 1 or (num_people == 1 and frame_idx >= 10):
                self.target_id = best_id
                self.target_locked = True
                print(f"[PoseDetector] Locked target subject ID={self.target_id} from {num_people} candidates")

            # Return the best candidate for current frame
            if best_id in all_ids:
                idx = all_ids.index(best_id)
                self.last_target_kps = all_kps[idx]
                self.last_target_bbox = all_boxes[idx]
                self.frames_target_tracked += 1
                self.lost_frames_count = 0
                return all_kps[idx], all_boxes[idx], best_id, is_multi_person, False
            else:
                return all_kps[0], all_boxes[0], all_ids[0], is_multi_person, False

        # Phase 2: Locked Target Tracking & Recovery with Spatial Continuity
        switched_or_reacquired = False
        target_idx: Optional[int] = None

        if self.target_id is not None and self.target_id in all_ids:
            target_idx = all_ids.index(self.target_id)
        else:
            # Target ID lost or changed by tracker — attempt recovery via spatial continuity
            if self.last_target_bbox is not None:
                last_cx = (self.last_target_bbox[0] + self.last_target_bbox[2]) / 2.0
                last_cy = (self.last_target_bbox[1] + self.last_target_bbox[3]) / 2.0
                last_area = (self.last_target_bbox[2] - self.last_target_bbox[0]) * (self.last_target_bbox[3] - self.last_target_bbox[1])

                best_match_idx = None
                best_match_dist = float('inf')

                for i, (kp, box) in enumerate(zip(all_kps, all_boxes)):
                    cx = (box[0] + box[2]) / 2.0
                    cy = (box[1] + box[3]) / 2.0
                    dist = math.hypot(cx - last_cx, cy - last_cy)
                    area = (box[2] - box[0]) * (box[3] - box[1])
                    area_ratio = min(area, last_area) / max(1.0, max(area, last_area))

                    # Must be within reasonable movement distance (< 25% of frame diagonal) and similar area
                    if dist < (0.28 * max_dist) and area_ratio > 0.40:
                        if dist < best_match_dist:
                            best_match_dist = dist
                            best_match_idx = i

                if best_match_idx is not None:
                    target_idx = best_match_idx
                    self.target_id = all_ids[best_match_idx]
                    switched_or_reacquired = (self.lost_frames_count > 0)
                    self.lost_frames_count = 0
                    print(f"[PoseDetector] Re-acquired target subject as ID={self.target_id} via spatial continuity")

        if target_idx is not None:
            # Target successfully tracked
            self.last_target_kps = all_kps[target_idx]
            self.last_target_bbox = all_boxes[target_idx]
            self.frames_target_tracked += 1
            self.lost_frames_count = 0
            return all_kps[target_idx], all_boxes[target_idx], self.target_id, is_multi_person, switched_or_reacquired

        # Target is lost in this frame
        self.lost_frames_count += 1
        if self.lost_frames_count <= MAX_LOST_FRAMES:
            # Pause counting, do NOT jump to random person
            return None, None, None, is_multi_person, False
        else:
            # Lost too long, wait for target without feeding invalid points
            return None, None, None, is_multi_person, False

    def get_tracking_stats(self) -> Dict[str, Any]:
        """Returns multi-person and tracking confidence statistics"""
        total = max(1, self.total_frames_processed)
        ratio = float(self.frames_target_tracked) / float(total)
        average_inference_seconds = (
            self.yolo_inference_seconds / self.yolo_inference_frames
            if self.yolo_inference_frames else 0.0
        )
        return {
            "multi_person_detected": self.multi_person_detected_in_video,
            "tracking_confidence": round(min(1.0, ratio), 2),
            "yolo_inference_frames": self.yolo_inference_frames,
            "yolo_inference_seconds": round(self.yolo_inference_seconds, 3),
            "yolo_average_inference_ms": round(average_inference_seconds * 1000, 1)
        }

    def _record_inference_time(self, elapsed_seconds: float) -> None:
        self.yolo_inference_frames += 1
        self.yolo_inference_seconds += elapsed_seconds
