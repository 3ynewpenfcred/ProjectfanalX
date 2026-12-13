package com.example.ui

import android.app.Application
import android.net.Uri
import android.provider.OpenableColumns
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.example.data.backend.BackendService
import com.example.data.backend.BackendServiceImpl
import com.example.data.local.AnalysisEntity
import com.example.data.local.AppDatabase
import com.example.data.model.AnalysisResult
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

enum class ExerciseMode(val key: String, val displayName: String) {
    PUSH_UP("pushup", "วิดพื้น (Push-up)"),
    SQUAT("squat", "สควอท (Squat)")
}

class MainViewModel(application: Application) : AndroidViewModel(application) {

    private val backendService: BackendService = BackendServiceImpl(
        application,
        AppDatabase.getDatabase(application).analysisDao()
    )

    private val _historyList = MutableStateFlow<List<AnalysisEntity>>(emptyList())
    val historyList: StateFlow<List<AnalysisEntity>> = _historyList.asStateFlow()

    private val sharedPrefs = application.getSharedPreferences("app_settings", android.content.Context.MODE_PRIVATE)

    private val _isDarkMode = MutableStateFlow(sharedPrefs.getBoolean("is_dark_mode", true))
    val isDarkMode: StateFlow<Boolean> = _isDarkMode.asStateFlow()

    fun toggleDarkMode() {
        val nextMode = !_isDarkMode.value
        _isDarkMode.value = nextMode
        sharedPrefs.edit().putBoolean("is_dark_mode", nextMode).apply()
    }

    private val _isLoggedIn = MutableStateFlow(false)
    val isLoggedIn: StateFlow<Boolean> = _isLoggedIn.asStateFlow()

    private val _userName = MutableStateFlow("Panya")
    val userName: StateFlow<String> = _userName.asStateFlow()

    private val _userEmail = MutableStateFlow("panya@gmail.com")
    val userEmail: StateFlow<String> = _userEmail.asStateFlow()

    private val _weeklyReps = MutableStateFlow(0)
    val weeklyReps: StateFlow<Int> = _weeklyReps.asStateFlow()

    private val _lastIntensity = MutableStateFlow("-")
    val lastIntensity: StateFlow<String> = _lastIntensity.asStateFlow()

    private var historyJob: Job? = null

    init {
        val wasLoggedIn = sharedPrefs.getBoolean("is_logged_in", false)
        val lastEmail = sharedPrefs.getString("last_active_user_email", null)
        if (wasLoggedIn && !lastEmail.isNullOrBlank()) {
            val savedName = sharedPrefs.getString("user_${lastEmail.lowercase().trim()}_name", "") ?: ""
            login(lastEmail, savedName)
        }
    }

    fun login(emailInput: String, nameInput: String = "") {
        val trimmedEmail = emailInput.ifBlank { "panya@gmail.com" }.lowercase().trim()
        val userKey = trimmedEmail

        val savedName = sharedPrefs.getString("user_${userKey}_name", null)
        val derivedName = when {
            !savedName.isNullOrBlank() -> savedName
            nameInput.isNotBlank() -> nameInput
            trimmedEmail.contains("@") -> trimmedEmail.substringBefore("@").replaceFirstChar { it.uppercase() }
            else -> trimmedEmail.replaceFirstChar { it.uppercase() }
        }

        val savedReps = sharedPrefs.getInt("user_${userKey}_weekly_reps", 0)
        val savedIntensity = sharedPrefs.getString("user_${userKey}_last_intensity", "-") ?: "-"

        _userEmail.value = trimmedEmail
        _userName.value = derivedName
        _weeklyReps.value = savedReps
        _lastIntensity.value = savedIntensity
        _isLoggedIn.value = true

        sharedPrefs.edit()
            .putString("user_${userKey}_name", derivedName)
            .putInt("user_${userKey}_weekly_reps", savedReps)
            .putString("user_${userKey}_last_intensity", savedIntensity)
            .putString("last_active_user_email", trimmedEmail)
            .putBoolean("is_logged_in", true)
            .apply()

        observeUserHistory(trimmedEmail)
    }

    private fun observeUserHistory(email: String) {
        historyJob?.cancel()
        historyJob = viewModelScope.launch {
            backendService.getUserHistoryFlow(email).collect { list ->
                _historyList.value = list
                val userKey = email.lowercase().trim()
                val resetTimestamp = sharedPrefs.getLong("user_${userKey}_weekly_reset_time", 0L)
                val relevantList = if (resetTimestamp > 0L) list.filter { it.timestamp >= resetTimestamp } else list

                val totalReps = relevantList.sumOf { it.reps }
                val latestIntensity = relevantList.firstOrNull()?.intensityLevel ?: "-"

                _weeklyReps.value = totalReps
                _lastIntensity.value = latestIntensity

                sharedPrefs.edit()
                    .putInt("user_${userKey}_weekly_reps", totalReps)
                    .putString("user_${userKey}_last_intensity", latestIntensity)
                    .apply()
            }
        }
    }

    fun logout() {
        _isLoggedIn.value = false
        historyJob?.cancel()
        _historyList.value = emptyList()
        resetTrainingSession()

        sharedPrefs.edit()
            .putBoolean("is_logged_in", false)
            .apply()
    }

    fun resetWeeklyData() {
        _weeklyReps.value = 0
        _lastIntensity.value = "-"
        val userKey = _userEmail.value.lowercase().trim()
        val now = System.currentTimeMillis()
        sharedPrefs.edit()
            .putInt("user_${userKey}_weekly_reps", 0)
            .putString("user_${userKey}_last_intensity", "-")
            .putLong("user_${userKey}_weekly_reset_time", now)
            .apply()
    }

    /**
     * Resets the entire workout training screen state back to initial Step 1
     */
    fun resetTrainingSession() {
        _analysisResult.value = null
        _selectedVideoUri.value = null
        _selectedVideoName.value = null
        _uploadProgress.value = 0f
        _isAnalyzing.value = false
        _statusMessage.value = "พร้อมสำหรับวิเคราะห์"
        _errorMessage.value = null
        _cameraViewOverride.value = "auto"
    }

    fun updateUserName(newName: String) {
        if (newName.isNotBlank()) {
            val trimmed = newName.trim()
            _userName.value = trimmed
            val userKey = _userEmail.value.lowercase().trim()
            sharedPrefs.edit().putString("user_${userKey}_name", trimmed).apply()
        }
    }

    private val _selectedMode = MutableStateFlow(ExerciseMode.PUSH_UP)
    val selectedMode: StateFlow<ExerciseMode> = _selectedMode.asStateFlow()

    private val _serverUrl = MutableStateFlow("http://10.0.2.2:8000")
    val serverUrl: StateFlow<String> = _serverUrl.asStateFlow()

    private val _allowFallback = MutableStateFlow(false)
    val allowFallback: StateFlow<Boolean> = _allowFallback.asStateFlow()

    private val _selectedVideoUri = MutableStateFlow<Uri?>(null)
    val selectedVideoUri: StateFlow<Uri?> = _selectedVideoUri.asStateFlow()

    private val _selectedVideoName = MutableStateFlow<String?>(null)
    val selectedVideoName: StateFlow<String?> = _selectedVideoName.asStateFlow()

    private val _isAnalyzing = MutableStateFlow(false)
    val isAnalyzing: StateFlow<Boolean> = _isAnalyzing.asStateFlow()

    private val _uploadProgress = MutableStateFlow(0f)
    val uploadProgress: StateFlow<Float> = _uploadProgress.asStateFlow()

    private val _statusMessage = MutableStateFlow("พร้อมสำหรับวิเคราะห์")
    val statusMessage: StateFlow<String> = _statusMessage.asStateFlow()

    private val _analysisResult = MutableStateFlow<AnalysisResult?>(null)
    val analysisResult: StateFlow<AnalysisResult?> = _analysisResult.asStateFlow()

    private val _errorMessage = MutableStateFlow<String?>(null)
    val errorMessage: StateFlow<String?> = _errorMessage.asStateFlow()

    private val _showServerDialog = MutableStateFlow(false)
    val showServerDialog: StateFlow<Boolean> = _showServerDialog.asStateFlow()

    private val _showHistorySheet = MutableStateFlow(false)
    val showHistorySheet: StateFlow<Boolean> = _showHistorySheet.asStateFlow()

    private val _cameraViewOverride = MutableStateFlow("auto")
    val cameraViewOverride: StateFlow<String> = _cameraViewOverride.asStateFlow()

    fun setCameraViewOverride(view: String) {
        _cameraViewOverride.value = view
    }

    fun selectMode(mode: ExerciseMode) {
        if (_selectedMode.value != mode) {
            _selectedMode.value = mode
            if (_analysisResult.value != null) {
                _analysisResult.value = null
                _statusMessage.value = "เปลี่ยนเป็น ${mode.displayName} (พร้อมวิเคราะห์)"
            }
        }
    }

    fun setServerUrl(url: String, fallback: Boolean) {
        _serverUrl.value = url.trim()
        _allowFallback.value = fallback
    }

    fun selectVideo(uri: Uri) {
        _selectedVideoUri.value = uri
        val fileName = getFileNameFromUri(uri)
        _selectedVideoName.value = fileName
        _errorMessage.value = null
        _analysisResult.value = null
        _uploadProgress.value = 0f
        _statusMessage.value = "เลือกวิดีโอ: $fileName"
    }

    fun startAnalysis() {
        val uri = _selectedVideoUri.value ?: run {
            _errorMessage.value = "กรุณาเลือกไฟล์วิดีโอก่อนกดเริ่มวิเคราะห์"
            return
        }

        viewModelScope.launch {
            _isAnalyzing.value = true
            _errorMessage.value = null
            _uploadProgress.value = 0f
            _analysisResult.value = null
            _statusMessage.value = "กำลังเริ่มต้นการวิเคราะห์..."

            val currentUserEmail = _userEmail.value

            val result = backendService.analyzeVideo(
                baseUrl = _serverUrl.value,
                videoUri = uri,
                mode = _selectedMode.value.key,
                userEmail = currentUserEmail,
                cameraView = _cameraViewOverride.value,
                onProgress = { progress, status ->
                    _uploadProgress.value = progress
                    _statusMessage.value = status
                },
                allowFallback = _allowFallback.value
            )

            _isAnalyzing.value = false

            result.onSuccess { data ->
                _analysisResult.value = data
                _statusMessage.value = "✅ วิเคราะห์เสร็จสมบูรณ์!"

                val currentReps = _weeklyReps.value + data.reps
                val newIntensity = data.intensityLevel

                _weeklyReps.value = currentReps
                _lastIntensity.value = newIntensity

                val userKey = currentUserEmail.lowercase().trim()
                sharedPrefs.edit()
                    .putInt("user_${userKey}_weekly_reps", currentReps)
                    .putString("user_${userKey}_last_intensity", newIntensity)
                    .apply()

                if (!data.localVideoPath.isNullOrBlank() && java.io.File(data.localVideoPath).exists()) {
                    _selectedVideoUri.value = Uri.fromFile(java.io.File(data.localVideoPath))
                    _selectedVideoName.value = "วิดีโอประมวลผล YOLO Skeleton Overlay (บันทึกในเครื่อง)"
                } else {
                    val videoUri = backendService.resolveAnnotatedVideoUri(_serverUrl.value, data.annotatedVideoUrl)
                    if (videoUri != null) {
                        _selectedVideoUri.value = videoUri
                        _selectedVideoName.value = "วิดีโอประมวลผล YOLO Skeleton Overlay"
                    }
                }
            }.onFailure { error ->
                _errorMessage.value = error.localizedMessage ?: "เกิดข้อผิดพลาดไม่ทราบสาเหตุ"
                _statusMessage.value = "❌ การวิเคราะห์ล้มเหลว"
            }
        }
    }

    suspend fun checkServerHealth(url: String): Boolean {
        return backendService.checkHealth(url)
    }

    fun loadHistoryEntity(entity: AnalysisEntity) {
        val parsedResult = backendService.parseHistoryEntity(entity)
        if (parsedResult != null) {
            val mode = if (entity.exerciseMode.contains("pushup")) ExerciseMode.PUSH_UP else ExerciseMode.SQUAT
            _selectedMode.value = mode
            _selectedVideoName.value = entity.videoFileName
            _analysisResult.value = parsedResult
            if (!entity.localVideoPath.isNullOrBlank() && java.io.File(entity.localVideoPath).exists()) {
                _selectedVideoUri.value = Uri.fromFile(java.io.File(entity.localVideoPath))
            } else {
                _selectedVideoUri.value = null
            }
            _statusMessage.value = "แสดงผลประวัติจากการบันทึก"
            _showHistorySheet.value = false
        } else {
            _errorMessage.value = "ไม่สามารถโหลดข้อมูลประวัติได้"
        }
    }

    fun deleteHistoryItem(id: Long) {
        viewModelScope.launch {
            backendService.deleteHistoryItem(id)
        }
    }

    fun setShowServerDialog(show: Boolean) {
        _showServerDialog.value = show
    }

    fun setShowHistorySheet(show: Boolean) {
        _showHistorySheet.value = show
    }

    fun clearError() {
        _errorMessage.value = null
    }

    private fun getFileNameFromUri(uri: Uri): String {
        var result: String? = null
        if (uri.scheme == "content") {
            val cursor = getApplication<Application>().contentResolver.query(uri, null, null, null, null)
            cursor?.use {
                if (it.moveToFirst()) {
                    val index = it.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                    if (index != -1) {
                        result = it.getString(index)
                    }
                }
            }
        }
        if (result == null) {
            result = uri.path
            val cut = result?.lastIndexOf('/')
            if (cut != null && cut != -1) {
                result = result?.substring(cut + 1)
            }
        }
        return result ?: "video_clip.mp4"
    }
}

