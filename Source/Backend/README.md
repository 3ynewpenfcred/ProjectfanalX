# Biomechanics Backend Server

FastAPI server for pose detection and biomechanics analysis of push-up and squat videos.
Backend source is separated from the YOLO weights, which live in `Source/Models`.

## Requirements

- Python 3.10+
- Packages listed in `requirements.txt`
- The default model file `../Models/yolo26l-pose.pt`
- A CUDA-capable GPU is optional; CPU execution may be slower

## Run on Windows

From the repository root:

```powershell
cd Source\Backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

The server listens on `http://localhost:8000` by default. Configure `HOST` and
`PORT` to change the bind address or port.

## Model path

`config.py` derives the default model path from its own location, so the server
can be started from this directory without depending on the current working
directory. Set `MODEL_DIR` to use a different model directory, or set
`YOLO_MODEL_NAME` to override the complete model path/name.

## API

- `GET /` and `GET /health`: server and model health
- `POST /analyze`: video analysis using multipart form data
- `POST /analyze/{exercise}`: analysis for a specified exercise
- `/docs`: interactive Swagger documentation

Analysis output videos are written to `static/` and exposed under `/static`.

## Tests

The backend test files are:

- `test_biomechanics_scenarios.py`
- `test_form_evaluator.py`
- `test_target_locking.py`
