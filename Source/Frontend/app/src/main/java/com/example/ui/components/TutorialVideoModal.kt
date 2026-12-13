package com.example.ui.components

import android.content.Context
import android.net.Uri
import android.widget.MediaController
import android.widget.VideoView
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.FitnessCenter
import androidx.compose.material.icons.filled.Folder
import androidx.compose.material.icons.filled.PlayCircleOutline
import androidx.compose.material.icons.filled.UploadFile
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.TabRowDefaults
import androidx.compose.material3.TabRowDefaults.tabIndicatorOffset
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import com.example.ui.ExerciseMode
import com.example.ui.theme.PrimaryGreen
import com.example.ui.theme.PrimaryGreenLight

@Composable
fun TutorialVideoModal(
    initialMode: ExerciseMode = ExerciseMode.PUSH_UP,
    onDismissRequest: () -> Unit
) {
    var selectedExercise by remember { mutableStateOf(initialMode) }
    val context = LocalContext.current

    // Determine raw resource URI for selected mode
    val rawResName = when (selectedExercise) {
        ExerciseMode.PUSH_UP -> "tutorial_pushup"
        ExerciseMode.SQUAT -> "tutorial_squat"
    }

    val rawResId = remember(selectedExercise, context) {
        context.resources.getIdentifier(rawResName, "raw", context.packageName)
    }

    val activeVideoUri: Uri? = if (rawResId != 0) {
        Uri.parse("android.resource://${context.packageName}/$rawResId")
    } else {
        null
    }

    Dialog(
        onDismissRequest = onDismissRequest,
        properties = DialogProperties(usePlatformDefaultWidth = false)
    ) {
        Surface(
            modifier = Modifier
                .fillMaxWidth(0.95f)
                .clip(RoundedCornerShape(24.dp))
                .testTag("tutorial_video_modal"),
            color = MaterialTheme.colorScheme.surface,
            tonalElevation = 6.dp
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(20.dp)
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                // Header Row
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Box(
                            modifier = Modifier
                                .size(36.dp)
                                .clip(CircleShape)
                                .background(PrimaryGreenLight),
                            contentAlignment = Alignment.Center
                        ) {
                            Icon(
                                imageVector = Icons.Default.PlayCircleOutline,
                                contentDescription = null,
                                tint = PrimaryGreen,
                                modifier = Modifier.size(22.dp)
                            )
                        }
                        Column {
                            Text(
                                text = "วิดีโอสอนท่าออกกำลังกาย",
                                fontSize = 17.sp,
                                fontWeight = FontWeight.Bold,
                                color = MaterialTheme.colorScheme.onSurface
                            )
                            Text(
                                text = "หลักชีวกลศาสตร์ (Biomechanics Guide)",
                                fontSize = 11.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    }

                    IconButton(
                        onClick = onDismissRequest,
                        modifier = Modifier
                            .size(32.dp)
                            .testTag("close_tutorial_modal_button")
                    ) {
                        Icon(
                            imageVector = Icons.Default.Close,
                            contentDescription = "ปิด",
                            tint = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }

                // Exercise Tabs (Push-up / Squat)
                TabRow(
                    selectedTabIndex = if (selectedExercise == ExerciseMode.PUSH_UP) 0 else 1,
                    containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.5f),
                    indicator = { tabPositions ->
                        TabRowDefaults.SecondaryIndicator(
                            Modifier.tabIndicatorOffset(
                                tabPositions[if (selectedExercise == ExerciseMode.PUSH_UP) 0 else 1]
                            ),
                            color = PrimaryGreen
                        )
                    },
                    modifier = Modifier.clip(RoundedCornerShape(12.dp))
                ) {
                    Tab(
                        selected = selectedExercise == ExerciseMode.PUSH_UP,
                        onClick = {
                            selectedExercise = ExerciseMode.PUSH_UP
                        },
                        text = {
                            Text(
                                text = "วิดพื้น (Push-up)",
                                fontWeight = if (selectedExercise == ExerciseMode.PUSH_UP) FontWeight.Bold else FontWeight.Normal,
                                color = if (selectedExercise == ExerciseMode.PUSH_UP) PrimaryGreen else MaterialTheme.colorScheme.onSurfaceVariant,
                                fontSize = 13.sp
                            )
                        }
                    )
                    Tab(
                        selected = selectedExercise == ExerciseMode.SQUAT,
                        onClick = {
                            selectedExercise = ExerciseMode.SQUAT
                        },
                        text = {
                            Text(
                                text = "สควอท (Squat)",
                                fontWeight = if (selectedExercise == ExerciseMode.SQUAT) FontWeight.Bold else FontWeight.Normal,
                                color = if (selectedExercise == ExerciseMode.SQUAT) PrimaryGreen else MaterialTheme.colorScheme.onSurfaceVariant,
                                fontSize = 13.sp
                            )
                        }
                    )
                }

                // Video Player Container
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .aspectRatio(16f / 9f)
                        .clip(RoundedCornerShape(16.dp))
                        .background(Color.Black)
                        .border(1.dp, MaterialTheme.colorScheme.outline.copy(alpha = 0.3f), RoundedCornerShape(16.dp)),
                    contentAlignment = Alignment.Center
                ) {
                    if (activeVideoUri != null) {
                        var videoViewRef by remember { mutableStateOf<VideoView?>(null) }

                        AndroidView(
                            factory = { ctx ->
                                VideoView(ctx).apply {
                                    val controller = MediaController(ctx)
                                    controller.setAnchorView(this)
                                    setMediaController(controller)
                                    setVideoURI(activeVideoUri)
                                    setOnPreparedListener { mp ->
                                        mp.isLooping = true
                                        start()
                                    }
                                    videoViewRef = this
                                }
                            },
                            update = { view ->
                                view.setVideoURI(activeVideoUri)
                                view.start()
                            },
                            modifier = Modifier.matchParentSize()
                        )

                        DisposableEffect(activeVideoUri) {
                            onDispose {
                                videoViewRef?.stopPlayback()
                            }
                        }
                    } else {
                        // Empty / Missing File Prompt
                        Column(
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(8.dp),
                            modifier = Modifier.padding(16.dp)
                        ) {
                            Icon(
                                imageVector = Icons.Default.Folder,
                                contentDescription = null,
                                tint = Color.LightGray,
                                modifier = Modifier.size(36.dp)
                            )
                            Text(
                                text = "ยังไม่มีไฟล์วิดีโอ $rawResName.mp4",
                                color = Color.White,
                                fontSize = 13.sp,
                                fontWeight = FontWeight.Bold
                            )
                            Text(
                                text = "วางไฟล์ได้ที่ app/src/main/res/raw/$rawResName.mp4",
                                color = Color.Gray,
                                fontSize = 11.sp
                            )
                        }
                    }
                }

                // Biomechanics Key Checkpoints Card
                Card(
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    shape = RoundedCornerShape(16.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, MaterialTheme.colorScheme.outline.copy(alpha = 0.3f)),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(
                        modifier = Modifier.padding(14.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(6.dp)
                        ) {
                            Icon(
                                imageVector = Icons.Default.FitnessCenter,
                                contentDescription = null,
                                tint = PrimaryGreen,
                                modifier = Modifier.size(18.dp)
                            )
                            Text(
                                text = if (selectedExercise == ExerciseMode.PUSH_UP) "จุดโฟกัสชีวกลศาสตร์: ท่าวิดพื้น" else "จุดโฟกัสชีวกลศาสตร์: ท่าสควอท",
                                fontSize = 14.sp,
                                fontWeight = FontWeight.Bold,
                                color = MaterialTheme.colorScheme.onSurface
                            )
                        }

                        if (selectedExercise == ExerciseMode.PUSH_UP) {
                            CheckpointItem(
                                title = "1. มุมงอข้อศอกตอนลงสุด (Elbow Angle)",
                                desc = "ย่อลงจนมุมข้อศอกอยู่ระหว่าง 80° - 100° (ประมาณ 90°) ศอกทำมุมเฉียง ~45° กับลำตัว ไม่กางออกข้างมากเกินไป"
                            )
                            CheckpointItem(
                                title = "2. แนวแกนกลางลำตัวตรง (Body Alignment)",
                                desc = "เกร็งหน้าท้องและสะโพก ศีรษะ หลัง สะโพก จนถึงส้นเท้าเป็นเส้นตรง ไม่งอตัวหรือแอ่นเอว"
                            )
                            CheckpointItem(
                                title = "3. ดันขึ้นสุดอย่างนุ่มนวล (Full Extension)",
                                desc = "ดันขึ้นจนแขนเหยียดตรงพอดี (มุมภายใน ~150°-160°) ไม่ล็อกข้อศอกกระแทกแรง"
                            )
                            CheckpointItem(
                                title = "4. การจัดมุมกล้อง (Camera View)",
                                desc = "ตั้งกล้องด้านข้าง 90° ห่าง 2.0-3.0 เมตร ระดับสายตา เพื่อให้ AI จับจุดข้อต่อครบถ้วน"
                            )
                        } else {
                            CheckpointItem(
                                title = "1. ความลึกของสะโพก (Squat Depth)",
                                desc = "ย่อสะโพกลงให้ขนานหรือต่ำกว่าแนวหัวเข่า (มุมเข่า 80° - 100°) สะโพกดันไปด้านหลังคล้ายนั่งเก้าอี้"
                            )
                            CheckpointItem(
                                title = "2. แนวกระดูกสันหลัง (Spine Neutral)",
                                desc = "อกผาย ไหล่เปิด รักษาแนวหลังตรงตามธรรมชาติ ไม่โน้มตัวไปข้างหน้ามากเกินไป"
                            )
                            CheckpointItem(
                                title = "3. ทิศทางหัวเข่า (Knee Tracking)",
                                desc = "เข่าชี้ไปตามแนวปลายเท้า ไม่หุบเข้าหากัน (Knee Valgus) น้ำหนักลงเต็มฝ่าเท้า"
                            )
                            CheckpointItem(
                                title = "4. การจัดมุมกล้อง (Camera View)",
                                desc = "ตั้งกล้องด้านข้าง 90° ห่าง 2.0-3.0 เมตร เห็นตั้งแต่ศีรษะถึงปลายเท้าตลอดการย่อ"
                            )
                        }
                    }
                }

                // Done Button
                Button(
                    onClick = onDismissRequest,
                    colors = ButtonDefaults.buttonColors(containerColor = PrimaryGreen),
                    shape = RoundedCornerShape(14.dp),
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(48.dp)
                        .testTag("dismiss_tutorial_button")
                ) {
                    Text(
                        text = "เข้าใจแล้ว พร้อมฝึกซ้อม",
                        color = Color.White,
                        fontSize = 14.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
            }
        }
    }
}

@Composable
private fun CheckpointItem(
    title: String,
    desc: String
) {
    Row(
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        modifier = Modifier.fillMaxWidth()
    ) {
        Icon(
            imageVector = Icons.Default.CheckCircle,
            contentDescription = null,
            tint = PrimaryGreen,
            modifier = Modifier
                .size(16.dp)
                .padding(top = 2.dp)
        )
        Column {
            Text(
                text = title,
                fontSize = 12.sp,
                fontWeight = FontWeight.Bold,
                color = MaterialTheme.colorScheme.onSurface
            )
            Text(
                text = desc,
                fontSize = 11.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                lineHeight = 15.sp
            )
        }
    }
}
