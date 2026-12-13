package com.example.data.backend

import android.content.Context
import android.net.Uri
import com.example.data.local.AnalysisDao
import com.example.data.local.AnalysisEntity
import com.example.data.model.AnalysisResult
import com.example.data.model.Fix
import com.example.data.repository.BiomechanicsRepository
import kotlinx.coroutines.flow.Flow

/**
 * Single entry point interface for all Backend Services (API, FastAPI, On-Device Fallback, and Local DB History)
 */
interface BackendService {
    val historyFlow: Flow<List<AnalysisEntity>>

    fun getUserHistoryFlow(userEmail: String): Flow<List<AnalysisEntity>>

    suspend fun checkHealth(baseUrl: String): Boolean

    suspend fun analyzeVideo(
        baseUrl: String,
        videoUri: Uri,
        mode: String,
        userEmail: String = "",
        cameraView: String? = null,
        onProgress: (progress: Float, status: String) -> Unit,
        allowFallback: Boolean = false
    ): Result<AnalysisResult>

    fun parseHistoryEntity(entity: AnalysisEntity): AnalysisResult?

    fun resolveAnnotatedVideoUri(baseUrl: String, relativeOrAbsoluteUrl: String?): Uri?

    suspend fun deleteHistoryItem(id: Long)

    suspend fun clearAllHistory()
}

class BackendServiceImpl(
    context: Context,
    analysisDao: AnalysisDao
) : BackendService {

    private val repository = BiomechanicsRepository(context, analysisDao)

    override val historyFlow: Flow<List<AnalysisEntity>> = repository.history

    override fun getUserHistoryFlow(userEmail: String): Flow<List<AnalysisEntity>> {
        return repository.getUserHistory(userEmail)
    }

    override suspend fun checkHealth(baseUrl: String): Boolean {
        return repository.checkHealth(baseUrl)
    }

    override suspend fun analyzeVideo(
        baseUrl: String,
        videoUri: Uri,
        mode: String,
        userEmail: String,
        cameraView: String?,
        onProgress: (progress: Float, status: String) -> Unit,
        allowFallback: Boolean
    ): Result<AnalysisResult> {
        return repository.analyzeVideo(baseUrl, videoUri, mode, userEmail, cameraView, onProgress, allowFallback)
    }

    override fun parseHistoryEntity(entity: AnalysisEntity): AnalysisResult? {
        return repository.parseHistoryEntity(entity)
    }

    override fun resolveAnnotatedVideoUri(baseUrl: String, relativeOrAbsoluteUrl: String?): Uri? {
        if (relativeOrAbsoluteUrl.isNullOrEmpty()) return null
        // If it points to a local file on device
        if (relativeOrAbsoluteUrl.startsWith("/") && java.io.File(relativeOrAbsoluteUrl).exists()) {
            return Uri.fromFile(java.io.File(relativeOrAbsoluteUrl))
        }
        val fullUrl = if (relativeOrAbsoluteUrl.startsWith("http://") || relativeOrAbsoluteUrl.startsWith("https://")) {
            relativeOrAbsoluteUrl
        } else {
            val sanitizedBase = baseUrl.trimEnd('/')
            val sanitizedPath = if (relativeOrAbsoluteUrl.startsWith("/")) relativeOrAbsoluteUrl else "/$relativeOrAbsoluteUrl"
            "$sanitizedBase$sanitizedPath"
        }
        return Uri.parse(fullUrl)
    }

    override suspend fun deleteHistoryItem(id: Long) {
        repository.deleteHistoryItem(id)
    }

    override suspend fun clearAllHistory() {
        repository.clearAllHistory()
    }
}
