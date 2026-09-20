"""
PPE Detection Module.

Uses OpenCV's Haar-cascade face detector to locate a worker in a frame,
then inspects the image regions above the head (helmet zone) and below
the shoulders (torso/vest zone) for high-visibility PPE colors
(safety yellow/orange/white for helmets, orange/yellow/lime for vests).

This is a lightweight, explainable heuristic detector suitable for a
prototype - not a production-grade deep-learning model - but it runs
fully offline with no external dependencies beyond OpenCV/NumPy.
"""

import cv2
import numpy as np

_face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

# HSV ranges for common high-visibility PPE colors
_HELMET_COLOR_RANGES = [
    ((15, 80, 120), (35, 255, 255)),   # yellow
    ((5, 100, 120), (18, 255, 255)),   # orange
    ((0, 0, 200), (180, 40, 255)),     # white
]
_VEST_COLOR_RANGES = [
    ((15, 80, 100), (35, 255, 255)),   # yellow/lime
    ((5, 100, 100), (18, 255, 255)),   # orange
]


def _color_fraction(region_bgr, ranges):
    if region_bgr.size == 0:
        return 0.0
    hsv = cv2.cvtColor(region_bgr, cv2.COLOR_BGR2HSV)
    mask_total = np.zeros(hsv.shape[:2], dtype=np.uint8)
    for lower, upper in ranges:
        mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
        mask_total = cv2.bitwise_or(mask_total, mask)
    return float(np.count_nonzero(mask_total)) / mask_total.size


def detect_ppe(image_path):
    """
    Analyze an image and return a dict:
    {
        person_detected: bool,
        helmet_detected: bool,
        vest_detected: bool,
        helmet_confidence: float (0-1),
        vest_confidence: float (0-1),
    }
    """
    img = cv2.imread(image_path)
    if img is None:
        return {"person_detected": False, "helmet_detected": False,
                "vest_detected": False, "helmet_confidence": 0.0, "vest_confidence": 0.0,
                "error": "Could not read image"}

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = _face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(40, 40))

    if len(faces) == 0:
        return {"person_detected": False, "helmet_detected": False,
                "vest_detected": False, "helmet_confidence": 0.0, "vest_confidence": 0.0}

    # Use the largest detected face as the worker
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    img_h, img_w = img.shape[:2]

    # Helmet region: box above the face
    helmet_y1 = max(0, y - int(h * 1.0))
    helmet_y2 = max(0, y - int(h * 0.1))
    helmet_region = img[helmet_y1:helmet_y2, max(0, x - int(w*0.2)):min(img_w, x + w + int(w*0.2))]
    helmet_conf = _color_fraction(helmet_region, _HELMET_COLOR_RANGES)

    # Vest region: box below the face (torso area)
    vest_y1 = min(img_h, y + h)
    vest_y2 = min(img_h, y + h + int(h * 2.5))
    vest_region = img[vest_y1:vest_y2, max(0, x - int(w*0.8)):min(img_w, x + w + int(w*0.8))]
    vest_conf = _color_fraction(vest_region, _VEST_COLOR_RANGES)

    return {
        "person_detected": True,
        "helmet_detected": helmet_conf > 0.12,
        "vest_detected": vest_conf > 0.10,
        "helmet_confidence": round(helmet_conf, 3),
        "vest_confidence": round(vest_conf, 3),
    }
