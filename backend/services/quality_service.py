import numpy as np
import cv2
import logging
from typing import List, Tuple

from config import get_settings
from schemas import QualityResult, ValidationStatus

logger = logging.getLogger(__name__)
settings = get_settings()


def check_quality(image: np.ndarray, bounding_box: dict = None) -> QualityResult:
    """
    Checks selfie quality across four dimensions:
      - Blur (Laplacian variance)
      - Brightness (mean pixel intensity)
      - Face size ratio (face area / total area)
      - Head angle (yaw/roll estimation via facial landmarks)
    """
    issues: List[str] = []

    # --- 1. Blur Detection ---
    blur_score = _compute_blur_score(image)
    is_blurry = blur_score < settings.BLUR_THRESHOLD
    if is_blurry:
        issues.append(f"Image is blurry (score: {blur_score:.1f}). Please hold still and ensure good focus.")

    # --- 2. Brightness ---
    brightness = _compute_brightness(image)
    brightness_ok = settings.MIN_BRIGHTNESS <= brightness <= settings.MAX_BRIGHTNESS
    if brightness < settings.MIN_BRIGHTNESS:
        issues.append("Image is too dark. Please move to a well-lit area.")
    elif brightness > settings.MAX_BRIGHTNESS:
        issues.append("Image is overexposed. Please avoid direct bright light behind you.")

    # --- 3. Face Size Ratio ---
    face_size_ratio = 0.0
    face_size_ok = False
    if bounding_box:
        img_h, img_w = image.shape[:2]
        face_area = bounding_box.get("w", 0) * bounding_box.get("h", 0)
        image_area = img_w * img_h
        face_size_ratio = face_area / (image_area + 1e-6)
        face_size_ok = face_size_ratio >= settings.MIN_FACE_SIZE_RATIO
        if not face_size_ok:
            issues.append(
                f"Face is too small ({face_size_ratio:.1%} of frame). "
                "Please move closer to the camera."
            )
    else:
        face_size_ok = True  # Skip if no bbox provided

    # --- 4. Head Angle ---
    head_angle, angle_ok = _estimate_head_angle(image)
    if not angle_ok:
        issues.append(
            f"Head is tilted too much ({head_angle:.1f}°). "
            "Please face the camera directly."
        )

    # --- Overall Status ---
    if not issues:
        status = ValidationStatus.PASS
        message = "Image quality is good."
    elif len(issues) == 1 and (is_blurry or not brightness_ok):
        status = ValidationStatus.WARNING
        message = "Minor quality issues detected."
    else:
        status = ValidationStatus.FAIL
        message = f"{len(issues)} quality issue(s) found."

    return QualityResult(
        blur_score=round(blur_score, 2),
        is_blurry=is_blurry,
        brightness=round(brightness, 2),
        brightness_ok=brightness_ok,
        face_size_ratio=round(face_size_ratio, 4),
        face_size_ok=face_size_ok,
        head_angle=round(head_angle, 2),
        head_angle_ok=angle_ok,
        status=status,
        message=message,
        issues=issues
    )


def _compute_blur_score(image: np.ndarray) -> float:
    """Laplacian variance — higher = sharper."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def _compute_brightness(image: np.ndarray) -> float:
    """Mean V-channel brightness in HSV space."""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV) if len(image.shape) == 3 else image
    return float(hsv[:, :, 2].mean())


def _estimate_head_angle(image: np.ndarray) -> Tuple[float, bool]:
    """
    Estimate head roll angle using face landmark detection.
    Uses OpenCV's Haar cascade + eye detection to estimate rotation.
    Returns (angle_degrees, is_acceptable).
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image

    # Use OpenCV's face + eye cascades
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")

    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)

    if len(faces) == 0:
        return 0.0, True  # Can't estimate — assume OK

    # Use the largest face
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    face_roi = gray[y:y + h, x:x + w]

    eyes = eye_cascade.detectMultiScale(face_roi, scaleFactor=1.1, minNeighbors=10)

    if len(eyes) < 2:
        return 0.0, True  # Can't estimate — assume OK

    # Sort eyes left to right
    eyes = sorted(eyes, key=lambda e: e[0])
    left_eye = eyes[0]
    right_eye = eyes[1]

    # Center points of each eye
    left_center = (left_eye[0] + left_eye[2] // 2, left_eye[1] + left_eye[3] // 2)
    right_center = (right_eye[0] + right_eye[2] // 2, right_eye[1] + right_eye[3] // 2)

    # Angle of line connecting eyes
    dx = right_center[0] - left_center[0]
    dy = right_center[1] - left_center[1]
    angle = float(np.degrees(np.arctan2(dy, dx)))

    is_ok = abs(angle) <= settings.MAX_HEAD_ANGLE_DEGREES

    return abs(angle), is_ok
