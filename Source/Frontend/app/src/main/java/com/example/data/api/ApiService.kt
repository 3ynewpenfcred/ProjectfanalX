package com.example.data.api

import com.example.data.model.AnalysisResult
import okhttp3.MultipartBody
import okhttp3.RequestBody
import retrofit2.Response
import retrofit2.http.GET
import retrofit2.http.Multipart
import retrofit2.http.POST
import retrofit2.http.Part

interface ApiService {
    @GET("/")
    suspend fun healthCheck(): Response<Map<String, String>>

    @Multipart
    @POST("analyze")
    suspend fun analyzeVideo(
        @Part video: MultipartBody.Part,
        @Part("mode") mode: RequestBody,
        @Part("camera_view") cameraView: RequestBody? = null
    ): Response<AnalysisResult>
}
