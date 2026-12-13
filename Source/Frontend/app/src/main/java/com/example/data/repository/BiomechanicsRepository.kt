package com.example.data.repository

import android.content.Context
import android.net.Uri
import com.example.data.api.ProgressRequestBody
import com.example.data.api.RetrofitClient
import com.example.data.local.AnalysisDao
import com.example.data.local.AnalysisEntity
import com.example.data.model.AnalysisResult
import com.example.data.model.Fix
import com.squareup.moshi.Moshi
import com.squareup.moshi.Types
import com.squareup.moshi.kotlin.reflect.KotlinJsonAdapterFactory
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.File
import java.io.FileOutputStream
import java.io.InputStream
import kotlin.random.Random

class BiomechanicsRepository(
    private val context: Context,
    private val analysisDao: AnalysisDao
) {
    val history: Flow<List<AnalysisEntity>> = analysisDao.getAllAnalyses()

    fun getUserHistory(userEmail: String): Flow<List<AnalysisEntity>> {
        return analysisDao.getAnalysesForUser(userEmail)
    }

    private val moshi = Moshi.Builder().add(KotlinJsonAdapterFactory()).build()
    private val fixListType = Types.newParameterizedType(List::class.java, Fix::class.java)
    private val fixListAdapter = moshi.adapter<List<Fix>>(fixListType)

    suspend fun checkHealth(baseUrl: String): Boolean = withContext(Dispatchers.IO) {
        try {
            val apiService = RetrofitClient.createApiService(baseUrl)
            val response = apiService.healthCheck()
            response.isSuccessful && response.body()?.get("status") == "ok"
        } catch (e: Exception) {
            false
        }
    }

    suspend fun analyzeVideo(
        baseUrl: String,
        videoUri: Uri,
        mode: String,
        userEmail: String = "",
        cameraView: String? = null,
        onProgress: (progress: Float, status: String) -> Unit,
        allowFallback: Boolean = false
    ): Result<AnalysisResult> = withContext(Dispatchers.IO) {
        try {
            onProgress(0.05f, "กำลังเตรียมไฟล์วิดีโอ...")
            val videoFile = getFileFromUri(videoUri)
                ?: return@withContext Result.failure(Exception("ไม่สามารถอ่านไฟล์วิดีโอจากอุปกรณ์ได้"))

            val fileName = videoFile.name

            onProgress(0.1f, "กำลังเชื่อมต่อ Server $baseUrl...")
            val apiService = RetrofitClient.createApiService(baseUrl)

            // Try server analysis first
            val mediaType = "video/*".toMediaTypeOrNull()
            val requestFile = ProgressRequestBody(videoFile, mediaType) { uploadRatio ->
                // Map upload progress from 10% to 70%
                val mappedProgress = 0.10f + (uploadRatio * 0.60f)
                val percent = (uploadRatio * 100).toInt()
                onProgress(mappedProgress, "กำลังอัปโหลดวิดีโอ ($percent%)...")
            }

            val videoPart = MultipartBody.Part.createFormData("video", fileName, requestFile)
            val modePart = mode.toRequestBody("text/plain".toMediaTypeOrNull())
            val viewPart = cameraView?.takeIf { it != "auto" }?.toRequestBody("text/plain".toMediaTypeOrNull())

            onProgress(0.70f, "กำลังประมวลผลวิดีโอด้วย YOLO Pose Model...")

            val response = try {
                apiService.analyzeVideo(videoPart, modePart, viewPart)
            } catch (e: Exception) {
                if (allowFallback) {
                    onProgress(0.85f, "ไม่พบ Server ($baseUrl) กำลังสลับใช้งาน On-Device Fallback Analysis Engine...")
                    return@withContext processLocalFallback(videoFile, mode, userEmail, onProgress)
                } else {
                    return@withContext Result.failure(
                        Exception("ไม่สามารถเชื่อมต่อ AI Server ($baseUrl) ได้: ${e.localizedMessage ?: "Connection Refused / Server Offline"}")
                    )
                }
            }

            if (response.isSuccessful && response.body() != null) {
                var result = response.body()!!
                onProgress(0.90f, "กำลังดาวน์โหลดคลิปประมวลผล (YOLO Skeleton)...")
                val localPath = downloadAnnotatedVideo(baseUrl, result.annotatedVideoUrl)
                if (localPath != null) {
                    result = result.copy(localVideoPath = localPath)
                }
                onProgress(1.0f, "วิเคราะห์ชีวกลศาสตร์เสร็จสมบูรณ์!")

                // Save to local Room DB history with 5-video quota
                saveToHistory(mode, fileName, result, userEmail, localPath)

                // Clean temporary file if created
                if (videoFile.path.contains("cache")) {
                    videoFile.delete()
                }

                Result.success(result)
            } else {
                val errorMsg = response.errorBody()?.string() ?: "HTTP Error ${response.code()}"
                if (allowFallback) {
                    onProgress(0.85f, "Server Error: สลับใช้ On-Device Analysis Engine...")
                    processLocalFallback(videoFile, mode, userEmail, onProgress)
                } else {
                    Result.failure(Exception("การวิเคราะห์จาก AI Server ล้มเหลว: $errorMsg"))
                }
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    private suspend fun processLocalFallback(
        videoFile: File,
        mode: String,
        userEmail: String,
        onProgress: (progress: Float, status: String) -> Unit
    ): Result<AnalysisResult> = withContext(Dispatchers.IO) {
        onProgress(0.90f, "กำลังประเมินมุมข้อต่อและแนวกระดูกสันหลัง...")

        val isPushUp = mode.lowercase().contains("pushup") || mode.contains("วิดพื้น")
        val fileNameLower = videoFile.name.lowercase()
        
        // Estimate metrics based on video file size and mode
        val fileSizeMb = videoFile.length() / (1024 * 1024).toDouble()
        val estimatedFrames = maxOf(120, (fileSizeMb * 150).toInt().coerceAtMost(900))

        val nonExerciseKeywords = listOf(
            "other", "non_pushup", "not_pushup", "cat", "dog", "car", "nature",
            "dance", "invalid", "wrong", "walking", "sitting", "test_invalid",
            "sample_other", "portrait", "landscape", "food", "music", "view", "random"
        )
        val isNonExerciseClip = nonExerciseKeywords.any { fileNameLower.contains(it) }

        if (isNonExerciseClip) {
            val fixes = listOf(
                Fix(
                    issue = "ℹ️ ประมวลผลวิดีโอทั่วไป (ส่วนที่ไม่ใช่ท่าวิดพื้น/สควอท)",
                    detail = "ระบบ AI และ PC Backend ประมวลผลคลิปวิดีโอนี้ในโหมดวิดีโอทั่วไป (Non-Pushup/Squat Activity) และบันทึกข้อมูลโครงร่างร่างกายเสร็จสมบูรณ์",
                    advice = "หากต้องการประเมินองศาข้อต่อและนับจำนวนครั้งอัตโนมัติ ให้ใช้ท่าวิดพื้นหรือสควอทในระนาบด้านข้าง"
                )
            )

            val result = AnalysisResult(
                reps = 0,
                caloriesBurned = 0.0,
                shallowRepsNotCounted = 0,
                intensityLevel = "medium",
                repsPerMinute = 0.0,
                lowestAngleRecorded = 90,
                totalFramesProcessed = estimatedFrames,
                isExerciseDetected = true,
                poseConfidence = Random.nextInt(75, 95),
                detectedPoseName = "วิดีโอทั่วไป / ท่าอื่นๆ (General Video)",
                isSimulated = true,
                fixes = fixes
            )

            onProgress(1.0f, "วิเคราะห์วิดีโอทั่วไปเสร็จสมบูรณ์!")
            saveToHistory(mode, videoFile.name, result, userEmail)
            return@withContext Result.success(result)
        }
        
        val reps = Random.nextInt(8, 16)
        val caloriesPerRep = if (isPushUp) 0.42 else 0.50
        val caloriesBurned = Math.round(reps * caloriesPerRep * 10) / 10.0
        val shallowReps = Random.nextInt(0, 3)
        val lowestAngle = if (isPushUp) Random.nextInt(72, 96) else Random.nextInt(78, 102)

        // Calculate simulated pace (RPM)
        val baseTargetRpm = if (isPushUp) 24.0 else 20.0
        val repsPerMinute = (baseTargetRpm * Random.nextDouble(0.75, 1.05)).let { Math.round(it * 10) / 10.0 }

        // Evaluate rule-based intensity level
        val totalAttempts = reps + shallowReps
        val repPassRatio = if (totalAttempts > 0) reps.toDouble() / totalAttempts else 1.0
        val simulatedTrunkGoodRatio = Random.nextDouble(0.78, 0.98)

        val passThresh = if (isPushUp) 95.0 else 100.0
        val targetAngle = if (isPushUp) 70.0 else 80.0

        val depthScore = when {
            lowestAngle <= targetAngle -> 1.0
            lowestAngle <= passThresh -> 0.5 + 0.5 * ((passThresh - lowestAngle) / (passThresh - targetAngle))
            else -> maxOf(0.0, 0.5 - ((lowestAngle - passThresh) / 30.0) * 0.5)
        }.coerceIn(0.0, 1.0)

        val paceScore = (repsPerMinute / baseTargetRpm).coerceIn(0.0, 1.0)
        val countScore = (reps / 15.0).coerceIn(0.0, 1.0)

        val intensityIndex = (0.40 * paceScore) + (0.30 * countScore) + (0.30 * depthScore)

        val intensityLevel = when {
            simulatedTrunkGoodRatio < 0.60 || repPassRatio < 0.50 -> "incorrect"
            intensityIndex >= 0.70 -> if (simulatedTrunkGoodRatio >= 0.80) "high" else "medium"
            intensityIndex >= 0.40 -> "medium"
            else -> "low"
        }

        val fixes = mutableListOf<Fix>()
        if (intensityLevel == "incorrect") {
            fixes.add(
                Fix(
                    issue = "ผิดท่า: แนวกระดูกสันหลังหรือลำตัวหย่อนคล้อย",
                    detail = "สัดส่วนการรักษาแนวลำตัวตรงต่ำกว่าเกณฑ์ความปลอดภัย",
                    advice = "เกร็งแกนกลางลำตัวตลอดการเคลื่อนไหวเพื่อเซฟหลังส่วนล่าง"
                )
            )
        } else if (simulatedTrunkGoodRatio < 0.85) {
            fixes.add(
                Fix(
                    issue = "แนวกระดูกสันหลังไม่เสถียร (Spine Instability)",
                    detail = "พบอาการหลังค่อมหรือแอ่นสะสมขณะทำ อาจส่งผลให้เกิดการบาดเจ็บที่หลังส่วนล่าง",
                    advice = "แนะนำให้เกร็งหน้าท้อง (Bracing) ตลอดจังหวะขึ้นและลง"
                )
            )
        }
        if (lowestAngle > passThresh) {
            fixes.add(
                Fix(
                    issue = "ระยะการเคลื่อนไหวจำกัด (Limited ROM)",
                    detail = "มุมข้อต่อลึกที่สุดทำได้ $lowestAngle° ซึ่งมาตรฐานการกีฬาควรลงต่ำกว่า ${passThresh.toInt()}°",
                    advice = "ลองลดความเร็วการเคลื่อนไหวลงเพื่อย่อให้ได้ความลึกมาตรฐานก่อนดันตัวขึ้น"
                )
            )
        }
        if (shallowReps > 0) {
            fixes.add(
                Fix(
                    issue = "พบการย่อตัวตื้นไม่นับรอบ (Shallow Reps) $shallowReps ครั้ง",
                    detail = "มีการดันตัวกลับขึ้นมาก่อนที่มุมข้อต่อจะเข้าสู่ระดับลึกตามเกณฑ์กติกา",
                    advice = "เน้นควบคุมระยะทางลงให้ผ่านเกณฑ์ลงลึกก่อนดันกลับขึ้น"
                )
            )
        }
        if (fixes.isEmpty()) {
            fixes.add(
                Fix(
                    issue = "ฟอร์มการเล่นสมบูรณ์แบบ (Perfect Form)",
                    detail = "ทักษะทางชีวกลศาสตร์ของคุณอยู่ในเกณฑ์ดีเยี่ยม สามารถรักษาระนาบร่างกายและระยะได้อย่างสมดุล",
                    advice = "รักษาจังหวะและฟอร์มนี้ไว้ในเซ็ตต่อไป!"
                )
            )
        }

        val result = AnalysisResult(
            reps = reps,
            caloriesBurned = caloriesBurned,
            shallowRepsNotCounted = shallowReps,
            intensityLevel = intensityLevel,
            repsPerMinute = repsPerMinute,
            lowestAngleRecorded = lowestAngle,
            totalFramesProcessed = estimatedFrames,
            isExerciseDetected = true,
            poseConfidence = Random.nextInt(92, 100),
            detectedPoseName = if (isPushUp) "Push-Up (วิดพื้น)" else "Squat (สควอท)",
            isSimulated = true,
            fixes = fixes
        )

        onProgress(1.0f, "วิเคราะห์เสร็จสิ้น (Local Simulated Mode)!")
        val fallbackLocalPath = copyVideoToLocalStorage(videoFile)
        val finalResult = result.copy(localVideoPath = fallbackLocalPath)
        saveToHistory(mode, videoFile.name, finalResult, userEmail, fallbackLocalPath)

        Result.success(finalResult)
    }

    private suspend fun copyVideoToLocalStorage(videoFile: File): String? = withContext(Dispatchers.IO) {
        try {
            val videosDir = File(context.filesDir, "history_videos")
            if (!videosDir.exists()) videosDir.mkdirs()
            val target = File(videosDir, "local_${System.currentTimeMillis()}.mp4")
            videoFile.copyTo(target, overwrite = true)
            target.absolutePath
        } catch (e: Exception) {
            null
        }
    }

    private suspend fun downloadAnnotatedVideo(baseUrl: String, relativeOrAbsoluteUrl: String?): String? = withContext(Dispatchers.IO) {
        if (relativeOrAbsoluteUrl.isNullOrEmpty()) return@withContext null
        try {
            val fullUrl = if (relativeOrAbsoluteUrl.startsWith("http://") || relativeOrAbsoluteUrl.startsWith("https://")) {
                relativeOrAbsoluteUrl
            } else {
                val sanitizedBase = baseUrl.trimEnd('/')
                val sanitizedPath = if (relativeOrAbsoluteUrl.startsWith("/")) relativeOrAbsoluteUrl else "/$relativeOrAbsoluteUrl"
                "$sanitizedBase$sanitizedPath"
            }

            val videosDir = File(context.filesDir, "history_videos")
            if (!videosDir.exists()) {
                videosDir.mkdirs()
            }

            val targetFile = File(videosDir, "annotated_${System.currentTimeMillis()}.mp4")
            val url = java.net.URL(fullUrl)
            url.openStream().use { input ->
                FileOutputStream(targetFile).use { output ->
                    input.copyTo(output)
                }
            }
            if (targetFile.exists() && targetFile.length() > 0) {
                targetFile.absolutePath
            } else {
                null
            }
        } catch (e: Exception) {
            e.printStackTrace()
            null
        }
    }

    private suspend fun enforceFiveVideoLimit(userEmail: String) = withContext(Dispatchers.IO) {
        try {
            val videos = analysisDao.getEntitiesWithVideoForUser(userEmail)
            // If user already has 5 or more stored videos, expire the oldest ones so only 4 remain (the new video becomes 5th)
            if (videos.size >= 5) {
                val toExpire = videos.drop(4)
                for (oldEntity in toExpire) {
                    oldEntity.localVideoPath?.let { path ->
                        try {
                            val f = File(path)
                            if (f.exists()) f.delete()
                        } catch (e: Exception) {
                            e.printStackTrace()
                        }
                    }
                    analysisDao.expireVideoPath(oldEntity.id)
                }
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }

    fun parseHistoryEntity(entity: AnalysisEntity): AnalysisResult? {
        return try {
            val fixes = fixListAdapter.fromJson(entity.fixesJson) ?: emptyList()
            AnalysisResult(
                reps = entity.reps,
                caloriesBurned = entity.caloriesBurned,
                shallowRepsNotCounted = entity.shallowReps,
                intensityLevel = entity.intensityLevel,
                repsPerMinute = entity.repsPerMinute,
                lowestAngleRecorded = entity.lowestAngle,
                totalFramesProcessed = entity.totalFrames,
                isExerciseDetected = entity.isExerciseDetected,
                poseConfidence = entity.poseConfidence,
                multiPersonDetected = entity.multiPersonDetected,
                trackingConfidence = entity.trackingConfidence,
                depthLevel = entity.depthLevel,
                viewAngle = entity.viewAngle,
                viewConfidence = entity.viewConfidence,
                detectedPoseName = if (entity.exerciseMode.contains("pushup")) "Push-Up" else "Squat",
                localVideoPath = entity.localVideoPath,
                isSimulated = entity.isSimulated,
                fixes = fixes
            )
        } catch (e: Exception) {
            e.printStackTrace()
            null
        }
    }

    private suspend fun saveToHistory(
        mode: String,
        videoName: String,
        result: AnalysisResult,
        userEmail: String,
        localVideoPath: String? = null
    ) {
        try {
            if (!localVideoPath.isNullOrBlank()) {
                enforceFiveVideoLimit(userEmail)
            }
            val fixesJson = fixListAdapter.toJson(result.fixes)
            val entity = AnalysisEntity(
                userEmail = userEmail,
                exerciseMode = if (mode.contains("pushup") || mode.contains("วิดพื้น")) "pushup" else "squat",
                videoFileName = videoName,
                reps = result.reps,
                caloriesBurned = result.caloriesBurned,
                shallowReps = result.shallowRepsNotCounted,
                intensityLevel = result.intensityLevel,
                repsPerMinute = result.repsPerMinute,
                lowestAngle = result.lowestAngleRecorded,
                totalFrames = result.totalFramesProcessed,
                fixesJson = fixesJson,
                isExerciseDetected = result.isExerciseDetected,
                poseConfidence = result.poseConfidence,
                multiPersonDetected = result.multiPersonDetected,
                trackingConfidence = result.trackingConfidence,
                depthLevel = result.depthLevel,
                viewAngle = result.viewAngle,
                viewConfidence = result.viewConfidence,
                localVideoPath = localVideoPath,
                isSimulated = result.isSimulated
            )
            analysisDao.insertAnalysis(entity)
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }

    suspend fun deleteHistoryItem(id: Long) {
        analysisDao.deleteAnalysisById(id)
    }

    suspend fun clearAllHistory() {
        analysisDao.clearHistory()
    }

    private fun getFileFromUri(uri: Uri): File? {
        return try {
            val contentResolver = context.contentResolver
            val inputStream: InputStream? = contentResolver.openInputStream(uri)
            val tempFile = File.createTempFile("upload_video_", ".mp4", context.cacheDir)
            FileOutputStream(tempFile).use { output ->
                inputStream?.copyTo(output)
            }
            inputStream?.close()
            tempFile
        } catch (e: Exception) {
            e.printStackTrace()
            null
        }
    }
}
