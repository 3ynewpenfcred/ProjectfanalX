package com.example.ui.components

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.CropLandscape
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.ScreenRotation
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.ui.theme.PrimaryGreen
import com.example.ui.theme.PrimaryGreenLight

data class CameraOption(
    val key: String,
    val title: String,
    val icon: ImageVector,
    val description: String,
    val isRecommended: Boolean = false
)

val cameraOptionsList = listOf(
    CameraOption(
        key = "auto",
        title = "อัตโนมัติ",
        icon = Icons.Default.AutoAwesome,
        description = "ระบบตรวจจับมุมกล้องอัตโนมัติจากสรีระร่างกาย (ด้านข้างให้ผลแม่นที่สุด)",
        isRecommended = false
    ),
    CameraOption(
        key = "side",
        title = "ด้านข้าง",
        icon = Icons.Default.CropLandscape,
        description = "ด้านข้าง (Sagittal Plane) ให้ผลการวิเคราะห์ชีวกลศาสตร์แม่นยำที่สุดตามมาตรฐาน",
        isRecommended = true
    ),
    CameraOption(
        key = "front_back",
        title = "ด้านหน้า",
        icon = Icons.Default.Person,
        description = "ด้านหน้าเป็นค่าประมาณ (2D Foreshortening) เหมาะสำหรับตรวจ Knee Valgus และข้อศอกกาง",
        isRecommended = false
    ),
    CameraOption(
        key = "diagonal",
        title = "เฉียง",
        icon = Icons.Default.ScreenRotation,
        description = "มุมเฉียงเป็นค่าประมาณ แนะนำให้ตั้งกล้องด้านข้างขนานกับลำตัวเพื่อความแม่นยำสูงสุด",
        isRecommended = false
    )
)

/**
 * Reusable Camera View Selector Component.
 * Supports 4 options (auto, side, front_back, diagonal) with icons,
 * wraps neatly in FlowRow on narrow screens (360dp+), touch target >= 48dp,
 * and shows contextual description and detected view feedback.
 */
@OptIn(ExperimentalLayoutApi::class, ExperimentalMaterial3Api::class)
@Composable
fun CameraViewSelector(
    selectedView: String,
    onSelectView: (String) -> Unit,
    modifier: Modifier = Modifier,
    detectedView: String? = null,
    detectedConfidence: Int? = null
) {
    val currentOption = cameraOptionsList.find { it.key == selectedView } ?: cameraOptionsList[0]

    Column(
        modifier = modifier.fillMaxWidth(),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        // Option Chips in FlowRow for responsive wrapping on any screen size
        FlowRow(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            cameraOptionsList.forEach { option ->
                val isSelected = selectedView == option.key
                FilterChip(
                    selected = isSelected,
                    onClick = { onSelectView(option.key) },
                    label = {
                        Text(
                            text = option.title,
                            fontSize = 13.sp,
                            fontWeight = if (isSelected) FontWeight.Bold else FontWeight.Medium
                        )
                    },
                    leadingIcon = {
                        Icon(
                            imageVector = option.icon,
                            contentDescription = option.title,
                            modifier = Modifier.size(16.dp),
                            tint = if (isSelected) PrimaryGreen else MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    },
                    shape = RoundedCornerShape(12.dp),
                    colors = FilterChipDefaults.filterChipColors(
                        containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.5f),
                        labelColor = MaterialTheme.colorScheme.onSurface,
                        selectedContainerColor = PrimaryGreenLight,
                        selectedLabelColor = PrimaryGreen
                    ),
                    border = FilterChipDefaults.filterChipBorder(
                        enabled = true,
                        selected = isSelected,
                        borderColor = MaterialTheme.colorScheme.outline.copy(alpha = 0.5f),
                        selectedBorderColor = PrimaryGreen,
                        borderWidth = 1.dp,
                        selectedBorderWidth = 1.5.dp
                    ),
                    modifier = Modifier
                        .heightIn(min = 48.dp)
                        .testTag("camera_option_${option.key}")
                )
            }
        }

        // Dynamic helper description based on the selected camera option
        AnimatedContent(
            targetState = currentOption,
            transitionSpec = { fadeIn() togetherWith fadeOut() },
            label = "CameraDescriptionAnim"
        ) { target ->
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(10.dp))
                    .background(
                        if (target.isRecommended) PrimaryGreenLight.copy(alpha = 0.7f)
                        else MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.4f)
                    )
                    .border(
                        width = 0.5.dp,
                        color = if (target.isRecommended) PrimaryGreen.copy(alpha = 0.4f)
                                else MaterialTheme.colorScheme.outline.copy(alpha = 0.3f),
                        shape = RoundedCornerShape(10.dp)
                    )
                    .padding(horizontal = 12.dp, vertical = 8.dp)
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(
                        imageVector = if (target.isRecommended) Icons.Default.CheckCircle else Icons.Default.Info,
                        contentDescription = null,
                        tint = if (target.isRecommended) PrimaryGreen else MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.size(16.dp)
                    )
                    Text(
                        text = target.description,
                        color = if (target.isRecommended) PrimaryGreen else MaterialTheme.colorScheme.onSurfaceVariant,
                        fontSize = 12.sp,
                        lineHeight = 16.sp
                    )
                }
            }
        }

        // Detected view banner when analysis is completed
        if (!detectedView.isNullOrBlank()) {
            val detectedLabel = when (detectedView) {
                "side" -> "ด้านข้าง (Side View)"
                "front_back" -> "ด้านหน้า/หลัง (Front/Back View)"
                "diagonal" -> "มุมเฉียง (Diagonal View)"
                else -> detectedView
            }
            val confText = if (detectedConfidence != null) " (ความเชื่อมั่น $detectedConfidence%)" else ""

            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(10.dp))
                    .background(PrimaryGreenLight)
                    .border(1.dp, PrimaryGreen, RoundedCornerShape(10.dp))
                    .padding(horizontal = 12.dp, vertical = 8.dp)
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(
                        imageVector = Icons.Default.AutoAwesome,
                        contentDescription = null,
                        tint = PrimaryGreen,
                        modifier = Modifier.size(18.dp)
                    )
                    Text(
                        text = "ตรวจพบมุม: $detectedLabel$confText",
                        color = PrimaryGreen,
                        fontSize = 12.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
            }
        }
    }
}
