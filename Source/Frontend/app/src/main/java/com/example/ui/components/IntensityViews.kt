package com.example.ui.components

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material.icons.filled.Bolt
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.data.model.IntensityLevel
import com.example.ui.theme.BiomechanicsTheme

val IntensityHighColor = Color(0xFF16A34A)       // Emerald Green (เข้มข้นมาก)
val IntensityMediumColor = Color(0xFFD97706)     // Warm Amber (เข้มข้นปานกลาง)
val IntensityLowColor = Color(0xFF0284C7)        // Sky Blue (เข้มข้นน้อย)
val IntensityIncorrectColor = Color(0xFFDC2626)  // Crimson Red (ผิดท่า)

fun intensityColor(level: IntensityLevel): Color {
    return when (level) {
        IntensityLevel.HIGH -> IntensityHighColor
        IntensityLevel.MEDIUM -> IntensityMediumColor
        IntensityLevel.LOW -> IntensityLowColor
        IntensityLevel.INCORRECT -> IntensityIncorrectColor
    }
}

fun intensityColor(key: String): Color {
    return intensityColor(IntensityLevel.fromKey(key))
}

@Composable
fun intensityContainerColor(level: IntensityLevel): Color {
    val isDark = isSystemInDarkTheme()
    return when (level) {
        IntensityLevel.HIGH -> if (isDark) Color(0xFF14532D).copy(alpha = 0.45f) else Color(0xFFDCFCE7)
        IntensityLevel.MEDIUM -> if (isDark) Color(0xFF78350F).copy(alpha = 0.45f) else Color(0xFFFEF3C7)
        IntensityLevel.LOW -> if (isDark) Color(0xFF0C4A6E).copy(alpha = 0.45f) else Color(0xFFE0F2FE)
        IntensityLevel.INCORRECT -> if (isDark) Color(0xFF7F1D1D).copy(alpha = 0.40f) else Color(0xFFFEE2E2)
    }
}

@Composable
fun intensityBorderColor(level: IntensityLevel): Color {
    val isDark = isSystemInDarkTheme()
    return when (level) {
        IntensityLevel.HIGH -> if (isDark) Color(0xFF15803D).copy(alpha = 0.6f) else Color(0xFF86EFAC)
        IntensityLevel.MEDIUM -> if (isDark) Color(0xFFB45309).copy(alpha = 0.6f) else Color(0xFFFCD34D)
        IntensityLevel.LOW -> if (isDark) Color(0xFF0369A1).copy(alpha = 0.6f) else Color(0xFF7DD3FC)
        IntensityLevel.INCORRECT -> if (isDark) Color(0xFFB91C1C).copy(alpha = 0.6f) else Color(0xFFFCA5A5)
    }
}

enum class BadgeSize {
    S, // Small: For compact lists, history rows
    M, // Medium: For bottom sheets, cards, metric grids
    L  // Large: For top result headers, hero sections
}

/**
 * Reusable IntensityBadge with unified design spec and S/M/L responsive sizing.
 * Provides clear warning for 'INCORRECT' without being overly flashy.
 */
@Composable
fun IntensityBadge(
    level: IntensityLevel,
    modifier: Modifier = Modifier,
    size: BadgeSize = BadgeSize.M,
    showIcon: Boolean = true
) {
    val primaryColor = intensityColor(level)
    val bgColor = intensityContainerColor(level)
    val strokeColor = intensityBorderColor(level)

    val (height, horizontalPad, verticalPad, iconSize, cornerRadius) = when (size) {
        BadgeSize.S -> Tuple5(24.dp, 8.dp, 2.dp, 12.dp, 8.dp)
        BadgeSize.M -> Tuple5(30.dp, 12.dp, 4.dp, 15.dp, 10.dp)
        BadgeSize.L -> Tuple5(38.dp, 16.dp, 6.dp, 18.dp, 12.dp)
    }

    val textStyle = when (size) {
        BadgeSize.S -> MaterialTheme.typography.labelSmall.copy(fontWeight = FontWeight.Bold, fontSize = 11.sp)
        BadgeSize.M -> MaterialTheme.typography.labelMedium.copy(fontWeight = FontWeight.Bold, fontSize = 13.sp)
        BadgeSize.L -> MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Bold, fontSize = 15.sp)
    }

    val iconVector = when (level) {
        IntensityLevel.HIGH -> Icons.Default.Bolt
        IntensityLevel.MEDIUM -> Icons.Default.CheckCircle
        IntensityLevel.LOW -> Icons.Default.Info
        IntensityLevel.INCORRECT -> Icons.Default.Warning
    }

    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.Center,
        modifier = modifier
            .height(height)
            .clip(RoundedCornerShape(cornerRadius))
            .background(bgColor)
            .border(1.dp, strokeColor, RoundedCornerShape(cornerRadius))
            .padding(horizontal = horizontalPad, vertical = verticalPad)
    ) {
        if (showIcon) {
            Icon(
                imageVector = iconVector,
                contentDescription = null,
                tint = primaryColor,
                modifier = Modifier.size(iconSize)
            )
            Spacer(modifier = Modifier.width(5.dp))
        }

        val displayText = when (size) {
            BadgeSize.S -> level.shortLabel
            BadgeSize.M -> level.formQualityLabel
            BadgeSize.L -> level.label
        }
        Text(
            text = displayText,
            color = primaryColor,
            style = textStyle,
            maxLines = 1
        )
    }
}

private data class Tuple5<A, B, C, D, E>(val a: A, val b: B, val c: C, val d: D, val e: E)

/**
 * Responsive Intensity Ring Gauge.
 * Dynamically scales its diameter and typography based on parent container constraints
 * so Thai text is never clipped on narrow (360dp) to large screens.
 */
@Composable
fun IntensityRingGauge(
    level: IntensityLevel,
    modifier: Modifier = Modifier
) {
    val targetSweep = when (level) {
        IntensityLevel.HIGH -> 270f
        IntensityLevel.MEDIUM -> 180f
        IntensityLevel.LOW -> 90f
        IntensityLevel.INCORRECT -> 45f
    }

    val animatedSweep by animateFloatAsState(
        targetValue = targetSweep,
        animationSpec = tween(durationMillis = 900),
        label = "IntensityRingSweep"
    )

    val color = intensityColor(level)
    val trackColor = color.copy(alpha = 0.16f)

    BoxWithConstraints(
        contentAlignment = Alignment.Center,
        modifier = modifier.fillMaxWidth()
    ) {
        // Adapt gauge size based on available container width
        val gaugeSize = (maxWidth * 0.44f).coerceIn(125.dp, 180.dp)
        val strokeWidth = (gaugeSize.value * 0.088f).dp

        Box(
            contentAlignment = Alignment.Center,
            modifier = Modifier.size(gaugeSize)
        ) {
            Canvas(modifier = Modifier.size(gaugeSize).padding(strokeWidth / 2)) {
                val strokePx = strokeWidth.toPx()
                val diameterOffset = strokePx / 2
                val arcSize = androidx.compose.ui.geometry.Size(
                    size.width - strokePx,
                    size.height - strokePx
                )
                val topLeft = androidx.compose.ui.geometry.Offset(diameterOffset, diameterOffset)

                // Background Track Arc (270 degrees)
                drawArc(
                    color = trackColor,
                    startAngle = 135f,
                    sweepAngle = 270f,
                    useCenter = false,
                    topLeft = topLeft,
                    size = arcSize,
                    style = Stroke(width = strokePx, cap = StrokeCap.Round)
                )

                // Active Arc
                drawArc(
                    color = color,
                    startAngle = 135f,
                    sweepAngle = animatedSweep,
                    useCenter = false,
                    topLeft = topLeft,
                    size = arcSize,
                    style = Stroke(width = strokePx, cap = StrokeCap.Round)
                )
            }

            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center,
                modifier = Modifier.padding(horizontal = 12.dp)
            ) {
                val labelSize = when {
                    gaugeSize < 135.dp -> 15.sp
                    gaugeSize < 155.dp -> 17.sp
                    else -> 19.sp
                }

                Text(
                    text = level.formQualityLabel,
                    color = color,
                    fontSize = labelSize,
                    fontWeight = FontWeight.Bold,
                    textAlign = TextAlign.Center,
                    maxLines = 1
                )
                Spacer(modifier = Modifier.height(2.dp))
                Text(
                    text = "ระดับ: ${level.shortLabel}",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelSmall,
                    fontSize = 11.sp,
                    textAlign = TextAlign.Center,
                    maxLines = 1
                )
            }
        }
    }
}

// ==============================================================================
// Previews for all 4 Levels across 3 screen widths (360dp, 400dp, 600dp)
// ==============================================================================

@Preview(name = "Intensity Badges - 360dp Narrow", widthDp = 360, showBackground = true)
@Composable
fun PreviewIntensityBadgesNarrow() {
    BiomechanicsTheme {
        Surface {
            Column(
                modifier = Modifier.padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text("Badges at 360dp", style = MaterialTheme.typography.titleSmall)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    IntensityBadge(IntensityLevel.HIGH, size = BadgeSize.S)
                    IntensityBadge(IntensityLevel.MEDIUM, size = BadgeSize.S)
                    IntensityBadge(IntensityLevel.LOW, size = BadgeSize.S)
                    IntensityBadge(IntensityLevel.INCORRECT, size = BadgeSize.S)
                }
                IntensityRingGauge(level = IntensityLevel.HIGH)
            }
        }
    }
}

@Preview(name = "Intensity Badges - 400dp Standard", widthDp = 400, showBackground = true)
@Composable
fun PreviewIntensityBadgesStandard() {
    BiomechanicsTheme {
        Surface {
            Column(
                modifier = Modifier.padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Text("Badges at 400dp", style = MaterialTheme.typography.titleSmall)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    IntensityBadge(IntensityLevel.HIGH, size = BadgeSize.M)
                    IntensityBadge(IntensityLevel.INCORRECT, size = BadgeSize.M)
                }
                IntensityRingGauge(level = IntensityLevel.INCORRECT)
            }
        }
    }
}

@Preview(name = "Intensity Badges - 600dp Tablet", widthDp = 600, showBackground = true)
@Composable
fun PreviewIntensityBadgesTablet() {
    BiomechanicsTheme {
        Surface {
            Column(
                modifier = Modifier.padding(24.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                Text("Badges at 600dp Tablet", style = MaterialTheme.typography.titleMedium)
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    IntensityBadge(IntensityLevel.HIGH, size = BadgeSize.L)
                    IntensityBadge(IntensityLevel.MEDIUM, size = BadgeSize.L)
                    IntensityBadge(IntensityLevel.LOW, size = BadgeSize.L)
                    IntensityBadge(IntensityLevel.INCORRECT, size = BadgeSize.L)
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceEvenly
                ) {
                    IntensityRingGauge(level = IntensityLevel.HIGH, modifier = Modifier.weight(1f))
                    IntensityRingGauge(level = IntensityLevel.MEDIUM, modifier = Modifier.weight(1f))
                    IntensityRingGauge(level = IntensityLevel.LOW, modifier = Modifier.weight(1f))
                    IntensityRingGauge(level = IntensityLevel.INCORRECT, modifier = Modifier.weight(1f))
                }
            }
        }
    }
}
