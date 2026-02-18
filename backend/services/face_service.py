import os
# Required for DeepFace compatibility with TensorFlow 2.16+
os.environ["TF_USE_LEGACY_KERAS"] = "1"

import numpy as np
import cv2
import cv2
from deepface import DeepFace
from typing import Optional, Tuple
import logging

from config import get_settings
from schemas import FaceDetectionResult, ValidationStatus

logger = logging.getLogger(__name__)
settings = get_settings()


def detect_faces(image: np.ndarray) -> Tuple[FaceDetectionResult, Optional[np.ndarray]]:
    """
    Detect faces in an image using the configured backend (default: SSD).
    Returns (FaceDetectionResult, aligned_face_image).
    """
    try:
        faces = DeepFace.extract_faces(
            img_path=image,
            detector_backend=settings.DETECTOR_BACKEND,
            enforce_detection=False,
            align=True
        )

        # Filter by confidence threshold
        valid_faces = [
            f for f in faces
            if f.get("confidence", 0) >= settings.FACE_CONFIDENCE_THRESHOLD
        ]

        if not valid_faces:
            return FaceDetectionResult(
                detected=False,
                confidence=0.0,
                face_count=0,
                status=ValidationStatus.FAIL,
                message="No face detected in the image. Please ensure your face is clearly visible."
            ), None

        if len(valid_faces) > 1:
            return FaceDetectionResult(
                detected=True,
                confidence=valid_faces[0]["confidence"],
                face_count=len(valid_faces),
                status=ValidationStatus.FAIL,
                message=f"Multiple faces detected ({len(valid_faces)}). Please ensure only one face is visible."
            ), None

        face = valid_faces[0]
        facial_area = face.get("facial_area", {})
        confidence = face.get("confidence", 1.0)

        return FaceDetectionResult(
            detected=True,
            confidence=round(confidence, 4),
            face_count=1,
            bounding_box={
                "x": facial_area.get("x", 0),
                "y": facial_area.get("y", 0),
                "w": facial_area.get("w", 0),
                "h": facial_area.get("h", 0)
            },
            status=ValidationStatus.PASS,
            message="Face detected successfully."
        ), face.get("face")

    except Exception as e:
        logger.error(f"Face detection error: {e}")
        return FaceDetectionResult(
            detected=False,
            confidence=0.0,
            face_count=0,
            status=ValidationStatus.FAIL,
            message=f"Face detection failed: {str(e)}"
        ), None


def get_face_embedding(image: np.ndarray, face_image: np.ndarray = None) -> Optional[list]:
    """
    Extract face embedding vector using DeepFace Facenet512 model.
    If 'face_image' (aligned face) is provided, skips detection.
    """
    try:
        # If aligned face is provided, skip detection
        if face_image is not None:
            # DeepFace.represent expects a path or logic to skip detection
            # When detector_backend is 'skip', it assumes the image is already the face
            img_input = face_image
            backend = "skip"
        else:
            img_input = image
            backend = settings.DETECTOR_BACKEND

        result = DeepFace.represent(
            img_path=img_input,
            model_name=settings.EMBEDDING_MODEL,
            detector_backend=backend,
            enforce_detection=True if backend != "skip" else False,
            align=True if backend != "skip" else False
        )
        if result and len(result) > 0:
            return result[0]["embedding"]
        return None
    except Exception as e:
        logger.error(f"Embedding extraction error: {e}")
        return None
