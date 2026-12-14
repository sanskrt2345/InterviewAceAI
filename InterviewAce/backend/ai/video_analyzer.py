"""Frame-by-frame computer vision: face count, head direction, shoulder alignment.

These are simple geometric measurements. They do NOT measure confidence,
personality or eye contact. Frames are processed in memory and never saved.
"""
import math
import threading
from pathlib import Path

MODEL_DIR = Path(__file__).parent / "models"
FACE_MODEL = MODEL_DIR / "face_landmarker.task"
POSE_MODEL = MODEL_DIR / "pose_landmarker_lite.task"

# Tunable thresholds (approximate, not scientifically validated).
TURN_LOW, TURN_HIGH = 0.35, 0.65  # nose position between the two face edges
TILT_LIMIT = 7.0                  # degrees
VISIBLE = 0.5                     # minimum landmark visibility

_lock = threading.Lock()  # MediaPipe objects must not be used by two requests at once
_detectors = None


class InvalidImage(ValueError):
    """The upload could not be read as an image."""


class VisionUnavailable(RuntimeError):
    """A library or model file is missing."""


def analyze_video() -> dict:
    """Used by the interview report. No confidence score is ever calculated."""
    return {
        "status": "not_implemented",
        "confidence_score": None,
        "message": "Camera observations are counts of what was visible. "
                   "No confidence score is calculated.",
    }


def _load_detectors():
    """Loads both models once, on the first frame, so the rest of the app works without them."""
    global _detectors
    if _detectors is None:
        missing = [p.name for p in (FACE_MODEL, POSE_MODEL) if not p.is_file()]
        if missing:
            raise VisionUnavailable(
                f"Missing model files: {', '.join(missing)}. Run: python download_models.py")
        try:
            import mediapipe as mp
            from mediapipe.tasks import python as tasks
            from mediapipe.tasks.python import vision

            face = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
                base_options=tasks.BaseOptions(model_asset_buffer=FACE_MODEL.read_bytes()),
                num_faces=4))
            pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
                base_options=tasks.BaseOptions(model_asset_buffer=POSE_MODEL.read_bytes())))
        except Exception as error:
            raise VisionUnavailable(f"MediaPipe could not start: {error}") from error
        _detectors = (mp, face, pose)
    return _detectors


def _decode(data: bytes):
    """Turns uploaded bytes into an OpenCV image."""
    import cv2
    import numpy as np

    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) if data else None
    if image is None or min(image.shape[:2]) < 64:
        raise InvalidImage("The file is not a readable image of at least 64x64 pixels.")
    height, width = image.shape[:2]
    if max(height, width) > 640:
        scale = 640 / max(height, width)
        image = cv2.resize(image, None, fx=scale, fy=scale)
    return image


def _head_direction(face) -> str:
    """Where the nose sits between the face edges. Directions are the candidate's own."""
    nose, edge_a, edge_b = face[1], face[234], face[454]
    width = edge_b.x - edge_a.x
    if width <= 0:
        return "unknown"
    ratio = (nose.x - edge_a.x) / width
    if ratio > TURN_HIGH:
        return "left"
    if ratio < TURN_LOW:
        return "right"
    return "forward"


def _face_position(face) -> str:
    xs, ys = [p.x for p in face], [p.y for p in face]
    inside = min(xs) > 0.02 and max(xs) < 0.98 and min(ys) > 0.02 and max(ys) < 0.98
    return "in_frame" if inside else "near_edge"


def _posture(pose, width: int, height: int):
    """Returns (status, tilt in degrees or None, observations)."""
    hidden = ("shoulders_not_visible", None,
              ["Sit further back so both shoulders are in view."])
    if not pose:
        return hidden
    left, right = pose[11], pose[12]  # the candidate's left and right shoulder
    if any(p.visibility < VISIBLE or not (0 <= p.x <= 1 and 0 <= p.y <= 1) for p in (left, right)):
        return hidden

    dx = abs(left.x - right.x) * width
    dy = (left.y - right.y) * height
    tilt = round(math.degrees(math.atan2(abs(dy), dx)), 1)
    notes = []
    if tilt > TILT_LIMIT:
        notes.append(f"Your {'left' if dy < 0 else 'right'} shoulder looks higher.")
    if not 0.3 <= (left.x + right.x) / 2 <= 0.7:
        notes.append("Move towards the centre of the frame.")
    status = "shoulders_tilted" if tilt > TILT_LIMIT else "shoulders_aligned"
    return status, tilt, notes


def analyze_frame(data: bytes) -> dict:
    """Analyses one JPEG/PNG frame and returns a JSON-friendly dictionary."""
    import cv2

    with _lock:
        mp, face_detector, pose_detector = _load_detectors()
        image = _decode(data)
        height, width = image.shape[:2]
        frame = mp.Image(image_format=mp.ImageFormat.SRGB,
                         data=cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        faces = face_detector.detect(frame).face_landmarks
        poses = pose_detector.detect(frame).pose_landmarks

    direction, position = "unknown", "out_of_frame"
    if len(faces) > 1:
        position = "multiple_faces"
        status, tilt, notes = "not_evaluated", None, ["Only the candidate should be in view."]
    else:
        status, tilt, notes = _posture(poses[0] if poses else None, width, height)
        if faces:
            direction, position = _head_direction(faces[0]), _face_position(faces[0])
            if position == "near_edge":
                notes.append("Your face is at the edge of the frame.")
        else:
            notes.insert(0, "No face detected. Check your position and lighting.")

    return {
        "face_detected": bool(faces),
        "face_count": len(faces),
        "face_position": position,
        "head_direction": direction,
        "posture_status": status,
        "shoulder_tilt_degrees": tilt,
        "observations": notes,
        "analysis_status": "success",
    }
