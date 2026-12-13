package com.example.data.local

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase

@Database(entities = [AnalysisEntity::class], version = 7, exportSchema = false)
abstract class AppDatabase : RoomDatabase() {
    abstract fun analysisDao(): AnalysisDao

    companion object {
        @Volatile
        private var INSTANCE: AppDatabase? = null

        val MIGRATION_6_7 = object : Migration(6, 7) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE analysis_history ADD COLUMN localVideoPath TEXT DEFAULT NULL")
                db.execSQL("ALTER TABLE analysis_history ADD COLUMN depthLevel TEXT NOT NULL DEFAULT 'parallel'")
                db.execSQL("ALTER TABLE analysis_history ADD COLUMN viewAngle TEXT NOT NULL DEFAULT 'side'")
                db.execSQL("ALTER TABLE analysis_history ADD COLUMN viewConfidence INTEGER NOT NULL DEFAULT 100")
                db.execSQL("ALTER TABLE analysis_history ADD COLUMN multiPersonDetected INTEGER NOT NULL DEFAULT 0")
                db.execSQL("ALTER TABLE analysis_history ADD COLUMN trackingConfidence REAL NOT NULL DEFAULT 1.0")
            }
        }

        fun getDatabase(context: Context): AppDatabase {
            return INSTANCE ?: synchronized(this) {
                val instance = Room.databaseBuilder(
                    context.applicationContext,
                    AppDatabase::class.java,
                    "biomechanics_db"
                )
                    .addMigrations(MIGRATION_6_7)
                    .build()
                INSTANCE = instance
                instance
            }
        }
    }
}
