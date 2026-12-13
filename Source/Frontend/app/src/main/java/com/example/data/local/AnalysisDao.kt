package com.example.data.local

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import kotlinx.coroutines.flow.Flow

@Dao
interface AnalysisDao {
    @Query("SELECT * FROM analysis_history WHERE userEmail = :userEmail OR userEmail = '' ORDER BY timestamp DESC")
    fun getAnalysesForUser(userEmail: String): Flow<List<AnalysisEntity>>

    @Query("SELECT * FROM analysis_history ORDER BY timestamp DESC")
    fun getAllAnalyses(): Flow<List<AnalysisEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertAnalysis(analysis: AnalysisEntity): Long

    @Query("SELECT * FROM analysis_history WHERE (userEmail = :userEmail OR userEmail = '') AND localVideoPath IS NOT NULL AND localVideoPath != '' ORDER BY timestamp DESC")
    suspend fun getEntitiesWithVideoForUser(userEmail: String): List<AnalysisEntity>

    @Query("UPDATE analysis_history SET localVideoPath = NULL WHERE id = :id")
    suspend fun expireVideoPath(id: Long)

    @Query("DELETE FROM analysis_history WHERE id = :id")
    suspend fun deleteAnalysisById(id: Long)

    @Query("DELETE FROM analysis_history WHERE userEmail = :userEmail")
    suspend fun clearHistoryForUser(userEmail: String)

    @Query("DELETE FROM analysis_history")
    suspend fun clearHistory()
}
