package com.example.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.data.model.Fix
import com.example.ui.theme.SuccessBg
import com.example.ui.theme.SuccessText
import com.example.ui.theme.WarningBg
import com.example.ui.theme.WarningText

@Composable
fun FixCard(
    fix: Fix,
    modifier: Modifier = Modifier
) {
    val isSuccess = fix.issue.contains("สมบูรณ์แบบ") || fix.issue.contains("Perfect") || fix.issue.contains("ดีมาก") || fix.issue.contains("ถูกต้อง")
    val isWarning = fix.issue.contains("เสถียร") || fix.issue.contains("จำกัด") || fix.issue.contains("ตื้น") || fix.issue.contains("ระวัง") || fix.issue.contains("เข่า")

    val cardBg = if (isSuccess) SuccessBg.copy(alpha = 0.2f) else if (isWarning) WarningBg.copy(alpha = 0.2f) else Color(0xFFFEF3C7).copy(alpha = 0.2f)
    val accentColor = if (isSuccess) SuccessText else if (isWarning) WarningText else Color(0xFFF59E0B)
    val icon = if (isSuccess) Icons.Default.CheckCircle else if (isWarning) Icons.Default.Warning else Icons.Default.Info

    Column(
        modifier = modifier
            .fillMaxWidth()
            .background(cardBg, RoundedCornerShape(16.dp))
            .border(1.dp, accentColor.copy(alpha = 0.3f), RoundedCornerShape(16.dp))
            .padding(14.dp)
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = accentColor,
                modifier = Modifier
                    .size(20.dp)
                    .padding(end = 6.dp)
            )
            Text(
                text = fix.issue,
                color = accentColor,
                fontSize = 14.sp,
                fontWeight = FontWeight.Bold
            )
        }

        if (fix.detail.isNotBlank()) {
            Spacer(modifier = Modifier.height(4.dp))
            Text(
                text = fix.detail,
                color = MaterialTheme.colorScheme.onSurface,
                fontSize = 12.sp,
                lineHeight = 18.sp
            )
        }

        if (fix.advice.isNotBlank()) {
            Spacer(modifier = Modifier.height(6.dp))
            Text(
                text = "👉 ${fix.advice}",
                color = MaterialTheme.colorScheme.onSurface,
                fontSize = 12.sp,
                fontWeight = FontWeight.Medium
            )
        }
    }
}



