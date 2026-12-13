# ==============================================================================
# State Machine & Hysteresis Repetition Counter (FSM)
# Prevents jitter noise and double counting when muscle fatigued or shaking
# Supports Side, Front/Back, and Diagonal camera perspectives
# ==============================================================================

from config import (
    PUSHUP_ELBOW_DOWN_THRESHOLD,
    PUSHUP_ELBOW_UP_THRESHOLD,
    SQUAT_KNEE_BOTTOM_THRESHOLD,
    SQUAT_KNEE_STANDING_THRESHOLD,
    DEPTH_QUARTER,
    DEPTH_HALF,
    DEPTH_PARALLEL,
    DEPTH_DEEP,
    SQUAT_HIP_DROP_MIN_RATIO,
    SQUAT_HIP_DROP_DEEP_RATIO,
    PUSHUP_FRONT_SHOULDER_DROP_RATIO,
    VIEW_FRONT_BACK
)

class ExerciseRepCounter:
    def __init__(self, exercise_mode: str):
        self.exercise_mode = exercise_mode.lower()
        self.rep_count = 0
        self.shallow_reps = 0
        self.state = "UP" if "push" in self.exercise_mode else "STANDING"
        self.lowest_angle = 180.0
        self.max_displacement = 0.0
        self.reached_bottom_in_current_rep = False
        self.current_rep_lowest_angle = 180.0
        self.current_rep_max_displacement = 0.0

    def classify_depth(self, angle: float, displacement: float) -> str:
        """
        Classifies exercise depth according to sports science standards:
        Squat: Straub & Powers (2024) (quarter, half, parallel, deep)
        (Internal angle = 180° - flexion_angle)
        """
        if "squat" in self.exercise_mode:
            if angle <= 70.0 or displacement >= SQUAT_HIP_DROP_DEEP_RATIO:
                return DEPTH_DEEP
            elif angle <= 90.0 or displacement >= (SQUAT_HIP_DROP_MIN_RATIO + 0.07):
                return DEPTH_PARALLEL
            elif angle <= SQUAT_KNEE_BOTTOM_THRESHOLD or displacement >= SQUAT_HIP_DROP_MIN_RATIO:
                return DEPTH_HALF
            elif angle <= 135.0 or displacement >= 0.10:
                return DEPTH_QUARTER
            else:
                return "shallow"
        else:
            if angle <= 70.0 or displacement >= 0.32:
                return DEPTH_DEEP
            elif angle <= PUSHUP_ELBOW_DOWN_THRESHOLD or displacement >= PUSHUP_FRONT_SHOULDER_DROP_RATIO:
                return DEPTH_PARALLEL
            elif angle <= 120.0 or displacement >= 0.12:
                return DEPTH_HALF
            else:
                return "shallow"

    def update(
        self,
        primary_angle: float,
        normalized_displacement: float = 0.0,
        view_mode: str = "side"
    ) -> dict:
        """
        Updates state machine with primary joint angle and normalized displacement.
        In Front view, 2D angles are foreshortened so normalized displacement is the primary metric.
        In Side/Diagonal view, joint angles are combined with normalized displacement.
        """
        if primary_angle < self.lowest_angle:
            self.lowest_angle = primary_angle
        if normalized_displacement > self.max_displacement:
            self.max_displacement = normalized_displacement

        if primary_angle < self.current_rep_lowest_angle:
            self.current_rep_lowest_angle = primary_angle
        if normalized_displacement > self.current_rep_max_displacement:
            self.current_rep_max_displacement = normalized_displacement

        rep_added = False
        shallow_added = False
        is_front = (view_mode == VIEW_FRONT_BACK)

        if "push" in self.exercise_mode:
            # Push-up FSM
            reached_down_threshold = (
                (normalized_displacement >= PUSHUP_FRONT_SHOULDER_DROP_RATIO) if is_front
                else (primary_angle <= PUSHUP_ELBOW_DOWN_THRESHOLD or normalized_displacement >= PUSHUP_FRONT_SHOULDER_DROP_RATIO)
            )
            reached_up_threshold = (
                (normalized_displacement <= 0.08) if is_front
                else (primary_angle >= PUSHUP_ELBOW_UP_THRESHOLD and normalized_displacement <= 0.08)
            )

            if self.state == "UP":
                if reached_down_threshold:
                    self.state = "DOWN"
                    self.reached_bottom_in_current_rep = True

            elif self.state == "DOWN":
                if reached_up_threshold:
                    if self.reached_bottom_in_current_rep:
                        self.rep_count += 1
                        rep_added = True
                    else:
                        self.shallow_reps += 1
                        shallow_added = True
                    self.state = "UP"
                    self.reached_bottom_in_current_rep = False
                    self.current_rep_lowest_angle = 180.0
                    self.current_rep_max_displacement = 0.0

        else:
            # Squat FSM: Joint angle + normalized hip drop (Section 3 & Straub & Powers 2024)
            reached_bottom_threshold = (
                (normalized_displacement >= SQUAT_HIP_DROP_MIN_RATIO) if is_front
                else (primary_angle <= SQUAT_KNEE_BOTTOM_THRESHOLD or normalized_displacement >= SQUAT_HIP_DROP_MIN_RATIO)
            )
            reached_standing_threshold = (
                (normalized_displacement <= 0.06) if is_front
                else (primary_angle >= SQUAT_KNEE_STANDING_THRESHOLD and normalized_displacement <= 0.07)
            )

            if self.state == "STANDING":
                if reached_bottom_threshold:
                    self.state = "BOTTOM"
                    self.reached_bottom_in_current_rep = True

            elif self.state == "BOTTOM":
                if reached_standing_threshold:
                    if self.reached_bottom_in_current_rep:
                        self.rep_count += 1
                        rep_added = True
                    else:
                        self.shallow_reps += 1
                        shallow_added = True
                    self.state = "STANDING"
                    self.reached_bottom_in_current_rep = False
                    self.current_rep_lowest_angle = 180.0
                    self.current_rep_max_displacement = 0.0

        current_depth = self.classify_depth(self.lowest_angle, self.max_displacement)

        return {
            "reps": self.rep_count,
            "shallow_reps": self.shallow_reps,
            "state": self.state,
            "rep_added": rep_added,
            "shallow_added": shallow_added,
            "lowest_angle": self.lowest_angle,
            "max_displacement": self.max_displacement,
            "depth_level": current_depth
        }
