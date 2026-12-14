# Computer Vision module

## Install (Windows, Command Prompt)
Python 3.10 to 3.12 (64-bit) is recommended. Run inside the project folder:

    cd backend
    py -3.12 -m venv venv
    venv\Scripts\activate
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    python download_models.py
    uvicorn main:app --reload

If you already have a working `venv` with Python 3.10 to 3.12, skip the `py -3.12` line.
Second terminal:

    cd frontend
    npm install
    npm run dev

`download_models.py` is needed once and needs internet. `start.bat` works afterwards.
If you see "DLL load failed", install the Microsoft Visual C++ Redistributable (x64).

## Test by hand
Open http://localhost:5173, start an interview, click **Turn camera on**, wait a few seconds.

| Do this | Expected |
|---|---|
| Look at the screen | 1 face detected, Facing forward |
| Turn your head clearly left, then right | Turned to your left / right |
| Leave the frame | You moved out of the frame |
| Bring a second person close | 2 faces detected |
| Sit back with both shoulders visible | Approximately aligned |
| Lean one shoulder down | Tilted |
| Block the camera permission | Permission message |
| Stop the backend | Cannot reach the backend |

## Automated tests
    pip install httpx
    python -m tests.test_vision
    python -m tests.test_vision C:\path\to\photo.jpg
    python -m tests.test_api
A `TypeError` printed from MediaPipe's `__del__` as a test script exits is a shutdown message;
the "passed" line shows the result.

## API
`POST /api/vision/analyze-frame`, multipart field `frame` (JPEG or PNG, max 1 MB).

    curl -F "frame=@photo.jpg;type=image/jpeg" http://localhost:8000/api/vision/analyze-frame

Fields: `face_detected`, `face_count`, `face_position` (in_frame, near_edge, out_of_frame, multiple_faces),
`head_direction` (forward, left, right, unknown), `posture_status` (shoulders_aligned, shoulders_tilted,
shoulders_not_visible, not_evaluated), `shoulder_tilt_degrees`, `observations`, `analysis_status`.
Errors: 400 invalid image, 413 too large, 415 wrong type, 422 no file, 503 models or MediaPipe missing.

## New files
| File | Purpose |
|---|---|
| `backend/download_models.py` | `main()` downloads the two Google model files into `ai/models/` |
| `backend/tests/test_vision.py` | `send()` uploads bytes; `main()` checks blank, invalid, wrong type, oversized and missing uploads |
| `backend/ai/models/` | Created by the download script |
| `COMPUTER_VISION.md` | This guide |

## Functions in `video_analyzer.py`
| Function | What it does |
|---|---|
| `analyze_video()` | Kept for the report. Returns no confidence score |
| `_load_detectors()` | Loads Face and Pose Landmarker once, on the first frame |
| `_decode()` | Bytes to OpenCV image, rejects bad input, shrinks to 640 px |
| `_head_direction()` | Position of the nose between the two face edges |
| `_face_position()` | Flags a face touching the frame edge |
| `_posture()` | Angle of the line between the shoulders; over 7 degrees is "tilted" |
| `analyze_frame()` | Runs everything and builds the JSON |

`InvalidImage` and `VisionUnavailable` become HTTP 400 and 503.
`analyze_frame()` in `routes/interview.py` checks type and size, then calls the analyzer.

## Frontend
- `Camera()` (App.jsx): preview, permission errors, one frame every 1.5 s, results. The inner `capture()`
  draws to a hidden canvas and waits for each reply before scheduling the next; `toggle()` turns the camera on or off.
- `analyzeFrame()` (api.js): sends the frame as `FormData`. `request()` now also handles uploads.

## Limitations
- Head direction is approximate and is not eye contact. Up and down are not measured.
- Works best at normal laptop distance with good light; small or distant faces may be missed.
- A tilted camera looks like tilted shoulders. Thresholds are hand-picked, not validated.
- Results are live only; they are not stored or added to the report.
