"""Downloads the two official MediaPipe model files (run once):  python download_models.py"""
from urllib.request import urlopen

from ai.video_analyzer import FACE_MODEL, MODEL_DIR, POSE_MODEL

BASE = "https://storage.googleapis.com/mediapipe-models"
FILES = {
    FACE_MODEL: f"{BASE}/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
    POSE_MODEL: f"{BASE}/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task",
}


def main():
    MODEL_DIR.mkdir(exist_ok=True)
    for path, url in FILES.items():
        if path.is_file():
            print(f"Already present: {path.name}")
            continue
        print(f"Downloading {path.name} ...")
        with urlopen(url, timeout=60) as response:
            data = response.read()
        path.write_bytes(data)  # written only after a complete download
        print(f"Saved {path}")


if __name__ == "__main__":
    main()
