package com.example.data.model

/**
 * Biomechanics Form & Intensity Evaluation Level
 * Combines Sports Science form quality criteria with workout intensity metrics:
 * - HIGH: ฟอร์มยอดเยี่ยม / จังหวะและความลึกสมบูรณ์ (Excellent Form & Pace)
 * - MEDIUM: ฟอร์มมาตรฐาน / ผ่านเกณฑ์ชีวกลศาสตร์ (Good Standard Form)
 * - LOW: ควรปรับปรุง / จังหวะช้าหรือย่อตื้น (Fair / Low Intensity)
 * - INCORRECT: ผิดท่า / สรีระไม่ผ่านเกณฑ์ความปลอดภัย (Incorrect / Safety Violation)
 */
enum class IntensityLevel(
    val key: String,
    val label: String,
    val shortLabel: String,
    val formQualityLabel: String,
    val description: String
) {
    HIGH(
        key = "high",
        label = "สวยมาก (ยอดเยี่ยม)",
        shortLabel = "สูง",
        formQualityLabel = "ยอดเยี่ยม",
        description = "จังหวะเร็ว จำนวนครั้งมาก และระยะเคลื่อนไหว (ROM) ลึกสมบูรณ์ตามหลักชีวกลศาสตร์"
    ),
    MEDIUM(
        key = "medium",
        label = "ปานกลาง (ถูกต้อง)",
        shortLabel = "ปานกลาง",
        formQualityLabel = "ถูกต้อง",
        description = "จังหวะและความลึกอยู่ในเกณฑ์มาตรฐานสากล แนวสรีระถูกต้องเหมาะสมสำหรับการฝึกซ้อม"
    ),
    LOW(
        key = "low",
        label = "น้อย (พอใช้)",
        shortLabel = "น้อย",
        formQualityLabel = "พอใช้",
        description = "จังหวะช้าหรือจำนวนครั้งยังน้อย ควรเพิ่มความต่อเนื่องและความลึกในการฝึก"
    ),
    INCORRECT(
        key = "incorrect",
        label = "ผิดท่า (ต้องแก้ไข)",
        shortLabel = "ผิดท่า",
        formQualityLabel = "ผิดท่า",
        description = "แนวลำตัวหย่อนคล้อย เอนเกินเกณฑ์ หรือหัวเข่าบิดเข้าด้านใน เสี่ยงต่อการบาดเจ็บ"
    );

    companion object {
        fun fromKey(key: String?): IntensityLevel {
            return when (key?.lowercase()?.trim()) {
                "high" -> HIGH
                "medium" -> MEDIUM
                "low" -> LOW
                "incorrect" -> INCORRECT
                else -> LOW
            }
        }
    }
}
