from typing import List, Optional
from pydantic import BaseModel, Field

class FixSchema(BaseModel):
    issue: str = Field(..., description="หัวข้อข้อควรปรับปรุง")
    detail: str = Field(..., description="คำแนะนำรายละเอียดตามหลักชีวกลศาสตร์")
    advice: str = Field(..., description="คำแนะนำในการฝึกซ้อม")

class AnalysisResponse(BaseModel):
    status: str = "success"
    reps: int = Field(..., description="จำนวนรอบออกกำลังกายที่สมบูรณ์")
    calories_burned: float = Field(..., description="แคลอรีที่เผาผลาญโดยประมาณ (kcal)")
    shallow_reps_not_counted: int = Field(0, description="จำนวนครั้งที่ย่อไม่ลึกพอตามเกณฑ์")
    intensity_level: str = Field(..., description="ระดับความเข้มข้น: high, medium, low, incorrect")
    reps_per_minute: float = Field(0.0, description="จังหวะความเร็ว (ครั้งต่อนาที)")
    lowest_angle_recorded: int = Field(..., description="มุมองศาต่ำสุดที่ทำได้")
    total_frames_processed: int = Field(..., description="จำนวนเฟรมทั้งหมดที่ประมวลผล")
    is_exercise_detected: bool = Field(True, description="ตรวจพบการออกกำลังกาย/สรีระร่างกายหรือไม่")
    pose_confidence: int = Field(100, description="ความมั่นใจในการตรวจจับท่าทาง (0-100%)")
    multi_person_detected: bool = Field(False, description="ตรวจพบมากกว่า 1 คนในคลิปหรือไม่")
    tracking_confidence: float = Field(1.0, description="สัดส่วนเฟรมที่ล็อกติดตามเป้าหมายสำเร็จ (0.0-1.0)")
    depth_level: str = Field("parallel", description="ระดับความลึก: quarter, half, parallel, deep")
    view_angle: str = Field("side", description="มุมกล้อง: side, front_back, diagonal")
    view_confidence: int = Field(100, description="ความมั่นใจมุมกล้อง (0-100%)")
    fixes: List[FixSchema] = Field(default_factory=list, description="รายการคำแนะนำและข้อแก้ไข")
    annotated_video_url: Optional[str] = Field(None, description="URL สำหรับดาวน์โหลดหรือเล่นวิดีโอที่มี Skeleton Overlay")

class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
    gpu_available: bool = False
    model_loaded: bool = True
