
# FastAPI Backend Server Entry Point (Senior Project BSIT68T3-10)
# Bodyweight Exercise Form Checking Application Using Image Processing
# ==============================================================================

import os
import tempfile
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import HOST, PORT, STATIC_DIR
from models.response_schemas import AnalysisResponse, HealthResponse
from services.video_processor import VideoProcessor

app = FastAPI(
    title="Bodyweight Exercise Form Checking Backend API",
    description="FastAPI Backend for YOLO-Pose Rule-Based Biomechanics Form & Intensity Analysis",
    version="1.0.0"
)

# Enable CORS for Android Application & Mobile Clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static directory for serving annotated skeleton output videos
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

video_processor = None
model_load_error = None

try:
    video_processor = VideoProcessor()
except Exception as e:
    model_load_error = str(e)
    print(f"[Main] Warning: Could not initialize VideoProcessor / YOLO Pose model: {e}")

@app.get("/", response_model=HealthResponse)
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint to verify backend connectivity and model load status"""
    is_loaded = (video_processor is not None and video_processor.pose_detector.use_yolo)
    return HealthResponse(
        status="ok" if is_loaded else "model_error",
        version="1.0.0",
        gpu_available=False,
        model_loaded=is_loaded
    )

@app.post("/analyze", response_model=AnalysisResponse)
@app.post("/analyze/{exercise}", response_model=AnalysisResponse)
async def analyze_workout_video(
    exercise: str = "pushup",
    mode: str = Form(None),
    camera_view: str = Form(None),
    view_override: str = Form(None),
    video: UploadFile = File(None),
    file: UploadFile = File(None),
    video_file: UploadFile = File(None)
):
    """
    Primary Video Analysis API Endpoint.
    Accepts multipart/form-data video upload and exercise mode ('pushup' or 'squat').
    Processes frame-by-frame with Pose Estimation, Kinematics & Hysteresis Rep Counter.
    Returns JSON report with reps, scores, biomechanics fixes, and annotated video URL.
    """
    selected_file = video or file or video_file
    if not selected_file:
        raise HTTPException(status_code=400, detail="No video file provided in form data.")

    if video_processor is None:
        raise HTTPException(
            status_code=503,
            detail=f"YOLO Pose model is not loaded on server: {model_load_error}"
        )

    exercise_mode = mode or exercise or "pushup"
    user_view = camera_view or view_override

    # Save uploaded file to temporary location
    try:
        suffix = os.path.splitext(selected_file.filename or ".mp4")[1] or ".mp4"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await selected_file.read()
            tmp.write(content)
            tmp_path = tmp.name

        # Process video with VideoProcessor pipeline
        results = video_processor.process_video_file(
            input_video_path=tmp_path,
            exercise_mode=exercise_mode,
            user_view_override=user_view
        )

        # Cleanup temp upload file
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

        return AnalysisResponse(
            status="success",
            reps=results["reps"],
            calories_burned=results["calories_burned"],
            shallow_reps_not_counted=results["shallow_reps_not_counted"],
            intensity_level=results["intensity_level"],
            reps_per_minute=results["reps_per_minute"],
            lowest_angle_recorded=results["lowest_angle_recorded"],
            total_frames_processed=results["total_frames_processed"],
            is_exercise_detected=results.get("is_exercise_detected", True),
            pose_confidence=results.get("pose_confidence", 100),
            multi_person_detected=results.get("multi_person_detected", False),
            tracking_confidence=results.get("tracking_confidence", 1.0),
            depth_level=results.get("depth_level", "parallel"),
            view_angle=results.get("view_angle", "side"),
            view_confidence=results.get("view_confidence", 100),
            fixes=results["fixes"],
            annotated_video_url=results["annotated_video_url"]
        )

    except Exception as e:
        print(f"[Backend Error] Failed during video analysis: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred during video processing: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    print(f"🚀 Starting Bodyweight Exercise Form Checking FastAPI Server on http://{HOST}:{PORT}")
    uvicorn.run("main:app", host=HOST, port=PORT, reload=True)
