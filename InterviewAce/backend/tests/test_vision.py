"""Run from backend/:  python -m tests.test_vision [photo.jpg]   (needs httpx and the models)"""
import sys

import cv2
import numpy as np
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)
URL = "/api/vision/analyze-frame"


def send(data, content_type="image/jpeg"):
    return client.post(URL, files={"frame": ("frame.jpg", data, content_type)})


def main():
    blank = cv2.imencode(".jpg", np.zeros((480, 640, 3), np.uint8))[1].tobytes()
    result = send(blank)
    assert result.status_code == 200, result.text
    assert result.json()["face_count"] == 0 and result.json()["head_direction"] == "unknown"
    assert send(b"not an image").status_code == 400
    assert send(b"text", "text/plain").status_code == 415
    assert send(b"x" * 1_000_001).status_code == 413
    assert client.post(URL).status_code == 422
    print("Vision endpoint checks passed.")
    if len(sys.argv) > 1:
        with open(sys.argv[1], "rb") as photo:
            print(send(photo.read()).json())


if __name__ == "__main__":
    main()
