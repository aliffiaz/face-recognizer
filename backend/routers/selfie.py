import time
import logging
import numpy as np
import cv2
from fastapi import APIRouter, File, UploadFile, Form, HTTPException, Depends
from typing import Optional

from schemas import (
    SelfieValidationResponse,
    RegisterSelfieResponse,
    MatchSelfieResponse,
    ValidationStatus
)
from services.face_service import detect_faces, get_face_embedding
from services.liveness_service import check_liveness
from services.quality_service import check_quality
from services.pinecone_service import store_embedding, match_embedding, delete_user_embeddings

logger = logging.getLogger(__name__)
router = APIRouter()


def _decode_image(file_bytes: bytes) -> np.ndarray:
    """Convert uploaded file bytes to numpy array (BGR)."""
    np_arr = np.frombuffer(file_bytes, np.uint8)
    image = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=422, detail="Could not decode image. Ensure it's a valid JPEG or PNG.")
    return image


@router.post("/selfie/validate", response_model=SelfieValidationResponse)
async def validate_selfie(
    file: UploadFile = File(..., description="Selfie image (JPEG/PNG)"),
    check_identity: bool = Form(False, description="Whether to match against stored embeddings"),
    user_id: Optional[str] = Form(None, description="User ID filter for identity matching")
):
    """
    Full selfie validation pipeline:
    1. Face detection
    2. Liveness detection
    3. Quality checks (blur, brightness, face size, head angle)
    4. Optional: Identity matching via Pinecone
    """
    start_time = time.time()

    # Read and decode image
    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise HTTPException(status_code=422, detail="Empty file uploaded.")

    image = _decode_image(file_bytes)

    # --- Step 1: Face Detection ---
    # --- Step 1: Face Detection ---
    face_result, aligned_face = detect_faces(image)

    if not face_result.detected:
        elapsed = (time.time() - start_time) * 1000
        return SelfieValidationResponse(
            overall_status=ValidationStatus.FAIL,
            face_detection=face_result,
            liveness=_skipped_liveness("Skipped — no face detected."),
            quality=_skipped_quality("Skipped — no face detected."),
            processing_time_ms=round(elapsed, 2),
            summary="Validation failed: No face detected."
        )

    # --- Step 2: Liveness Detection ---
    liveness_result = check_liveness(image)

    # --- Step 3: Quality Checks ---
    quality_result = check_quality(image, bounding_box=face_result.bounding_box)

    # --- Step 4: Identity Matching (optional) ---
    identity_result = None
    embedding_stored = False
    embedding_id = None

    if check_identity:
        embedding = get_face_embedding(image, face_image=aligned_face)
        if embedding:
            filter_meta = {"user_id": {"$eq": user_id}} if user_id else None
            identity_result = match_embedding(embedding, filter_metadata=filter_meta)
        else:
            logger.warning("Could not extract embedding for identity matching")

    # --- Overall Status ---
    statuses = [face_result.status, liveness_result.status, quality_result.status]
    if identity_result:
        statuses.append(identity_result.status)

    if ValidationStatus.FAIL in statuses:
        overall = ValidationStatus.FAIL
    elif ValidationStatus.WARNING in statuses:
        overall = ValidationStatus.WARNING
    else:
        overall = ValidationStatus.PASS

    # Build summary
    issues = []
    if face_result.status != ValidationStatus.PASS:
        issues.append(f"Face: {face_result.message}")
    if liveness_result.status == ValidationStatus.FAIL:
        issues.append(f"Liveness: {liveness_result.message}")
    if quality_result.issues:
        issues.extend(quality_result.issues)
    if identity_result and not identity_result.matched:
        issues.append(f"Identity: {identity_result.message}")

    summary = "All checks passed." if not issues else " | ".join(issues)

    elapsed = (time.time() - start_time) * 1000

    return SelfieValidationResponse(
        overall_status=overall,
        face_detection=face_result,
        liveness=liveness_result,
        quality=quality_result,
        identity_match=identity_result,
        embedding_stored=embedding_stored,
        embedding_id=embedding_id,
        processing_time_ms=round(elapsed, 2),
        summary=summary
    )


@router.post("/selfie/register", response_model=RegisterSelfieResponse)
async def register_selfie(
    file: UploadFile = File(..., description="Selfie image (JPEG/PNG)"),
    user_id: str = Form(..., description="Unique user ID"),
    metadata: Optional[str] = Form(None, description="Optional JSON metadata string")
):
    """
    Register a face: validate it then store its embedding in Pinecone.
    Used during onboarding/enrollment to create a reference for later matching.
    """
    import json

    file_bytes = await file.read()
    image = _decode_image(file_bytes)

    # Must detect a face first
    face_result, aligned_face = detect_faces(image)
    if not face_result.detected or face_result.face_count != 1:
        raise HTTPException(
            status_code=422,
            detail=face_result.message
        )

    # Extract embedding
    embedding = get_face_embedding(image, face_image=aligned_face)
    if not embedding:
        raise HTTPException(status_code=422, detail="Could not extract face embedding. Please try a clearer photo.")

    # Parse optional metadata
    extra_meta = {}
    if metadata:
        try:
            extra_meta = json.loads(metadata)
        except json.JSONDecodeError:
            pass

    # Store in Pinecone
    vector_id = store_embedding(embedding, user_id=user_id, metadata=extra_meta)

    return RegisterSelfieResponse(
        success=True,
        user_id=user_id,
        embedding_id=vector_id,
        message=f"Face registered successfully for user {user_id}."
    )


@router.post("/selfie/match", response_model=MatchSelfieResponse)
async def match_selfie(
    file: UploadFile = File(..., description="Selfie to match"),
    user_id: Optional[str] = Form(None, description="Optional user ID to match against specifically")
):
    """
    Match a selfie against stored embeddings in Pinecone.
    Returns the matched user ID and similarity score.
    """
    file_bytes = await file.read()
    image = _decode_image(file_bytes)

    face_result, aligned_face = detect_faces(image)
    if not face_result.detected:
        raise HTTPException(status_code=422, detail="No face detected in the uploaded image.")

    embedding = get_face_embedding(image, face_image=aligned_face)
    if not embedding:
        raise HTTPException(status_code=422, detail="Could not extract face embedding.")

    filter_meta = {"user_id": {"$eq": user_id}} if user_id else None
    identity_result = match_embedding(embedding, filter_metadata=filter_meta)

    return MatchSelfieResponse(
        matched=identity_result.matched,
        user_id=identity_result.match_id if identity_result.matched else None,
        similarity_score=identity_result.similarity_score,
        message=identity_result.message
    )


@router.delete("/selfie/user/{user_id}")
async def delete_user_face_data(user_id: str):
    """Delete all stored face embeddings for a user (GDPR / data removal)."""
    success = delete_user_embeddings(user_id)
    if not success:
        raise HTTPException(status_code=500, detail=f"Failed to delete embeddings for user {user_id}.")
    return {"success": True, "message": f"All face data deleted for user {user_id}."}


# --- Helpers ---

def _skipped_liveness(message: str):
    from schemas import LivenessResult
    return LivenessResult(
        is_live=False,
        confidence=0.0,
        status=ValidationStatus.FAIL,
        message=message
    )


def _skipped_quality(message: str):
    from schemas import QualityResult
    return QualityResult(
        status=ValidationStatus.FAIL,
        message=message
    )
