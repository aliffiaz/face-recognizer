from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class ValidationStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"


class FaceDetectionResult(BaseModel):
    detected: bool
    confidence: float = 0.0
    face_count: int = 0
    bounding_box: Optional[dict] = None
    status: ValidationStatus
    message: str


class LivenessResult(BaseModel):
    is_live: bool
    confidence: float = 0.0
    spoofing_detected: bool = False
    status: ValidationStatus
    message: str


class QualityResult(BaseModel):
    blur_score: float = 0.0
    is_blurry: bool = False
    brightness: float = 0.0
    brightness_ok: bool = False
    face_size_ratio: float = 0.0
    face_size_ok: bool = False
    head_angle: float = 0.0
    head_angle_ok: bool = False
    status: ValidationStatus
    message: str
    issues: List[str] = []


class IdentityMatchResult(BaseModel):
    matched: bool = False
    similarity_score: float = 0.0
    match_id: Optional[str] = None
    status: ValidationStatus
    message: str


class SelfieValidationResponse(BaseModel):
    overall_status: ValidationStatus
    face_detection: FaceDetectionResult
    liveness: LivenessResult
    quality: QualityResult
    identity_match: Optional[IdentityMatchResult] = None
    embedding_stored: bool = False
    embedding_id: Optional[str] = None
    processing_time_ms: float = 0.0
    summary: str


class RegisterSelfieRequest(BaseModel):
    user_id: str = Field(..., description="Unique user ID to associate with the face embedding")
    metadata: Optional[dict] = None


class RegisterSelfieResponse(BaseModel):
    success: bool
    user_id: str
    embedding_id: str
    message: str


class MatchSelfieResponse(BaseModel):
    matched: bool
    user_id: Optional[str] = None
    similarity_score: float = 0.0
    message: str
