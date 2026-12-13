package com.example.data.local

import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "analysis_history")
data class AnalysisEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val userEmail: String = "",
    val timestamp: Long = System.currentTimeMillis(),
    val exerciseMode: String,
    val videoFileName: String,
    val reps: Int,
    val caloriesBurned: Double = 0.0,
    val shallowReps: Int,
    val intensityLevel: String = "low",
    val repsPerMinute: Double = 0.0,
    val lowestAngle: Int,
    val totalFrames: Int,
    val fixesJson: String,
    val isExerciseDetected: Boolean = true,
    val poseConfidence: Int = 100,
    val multiPersonDetected: Boolean = false,
    val trackingConfidence: Double = 1.0,
    val depthLevel: String = "parallel",
    val viewAngle: String = "side",
    val viewConfidence: Int = 100,
    val localVideoPath: String? = null,
    val isSimulated: Boolean = false
)
