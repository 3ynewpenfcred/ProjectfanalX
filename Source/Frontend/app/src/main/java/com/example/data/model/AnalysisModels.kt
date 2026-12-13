package com.example.data.model

import com.squareup.moshi.Json
import com.squareup.moshi.JsonClass

@JsonClass(generateAdapter = true)
data class AnalysisResult(
    @Json(name = "reps") val reps: Int,
    @Json(name = "calories_burned") val caloriesBurned: Double = 0.0,
    @Json(name = "shallow_reps_not_counted") val shallowRepsNotCounted: Int = 0,
    @Json(name = "intensity_level") val intensityLevel: String = "low",
    @Json(name = "reps_per_minute") val repsPerMinute: Double = 0.0,
    @Json(name = "lowest_angle_recorded") val lowestAngleRecorded: Int = 90,
    @Json(name = "total_frames_processed") val totalFramesProcessed: Int = 0,
    @Json(name = "is_exercise_detected") val isExerciseDetected: Boolean = true,
    @Json(name = "pose_confidence") val poseConfidence: Int = 100,
    @Json(name = "multi_person_detected") val multiPersonDetected: Boolean = false,
    @Json(name = "tracking_confidence") val trackingConfidence: Double = 1.0,
    @Json(name = "depth_level") val depthLevel: String = "parallel",
    @Json(name = "view_angle") val viewAngle: String = "side",
    @Json(name = "view_confidence") val viewConfidence: Int = 100,
    @Json(name = "detected_pose_name") val detectedPoseName: String = "Push-Up",
    @Json(name = "annotated_video_url") val annotatedVideoUrl: String? = null,
    @Json(name = "local_video_path") val localVideoPath: String? = null,
    @Json(name = "is_simulated") val isSimulated: Boolean = false,
    @Json(name = "fixes") val fixes: List<Fix> = emptyList()
)

@JsonClass(generateAdapter = true)
data class Fix(
    @Json(name = "issue") val issue: String,
    @Json(name = "detail") val detail: String,
    @Json(name = "advice") val advice: String
)
