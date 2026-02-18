const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export interface FaceDetectionResult {
  detected: boolean;
  confidence: number;
  face_count: number;
  bounding_box?: { x: number; y: number; w: number; h: number };
  status: "pass" | "fail" | "warning";
  message: string;
}

export interface LivenessResult {
  is_live: boolean;
  confidence: number;
  spoofing_detected: boolean;
  status: "pass" | "fail" | "warning";
  message: string;
}

export interface QualityResult {
  blur_score: number;
  is_blurry: boolean;
  brightness: number;
  brightness_ok: boolean;
  face_size_ratio: number;
  face_size_ok: boolean;
  head_angle: number;
  head_angle_ok: boolean;
  status: "pass" | "fail" | "warning";
  message: string;
  issues: string[];
}

export interface IdentityMatchResult {
  matched: boolean;
  similarity_score: number;
  match_id?: string;
  status: "pass" | "fail" | "warning";
  message: string;
}

export interface SelfieValidationResponse {
  overall_status: "pass" | "fail" | "warning";
  face_detection: FaceDetectionResult;
  liveness: LivenessResult;
  quality: QualityResult;
  identity_match?: IdentityMatchResult;
  embedding_stored: boolean;
  embedding_id?: string;
  processing_time_ms: number;
  summary: string;
}

export interface RegisterSelfieResponse {
  success: boolean;
  user_id: string;
  embedding_id: string;
  message: string;
}

export interface MatchSelfieResponse {
  matched: boolean;
  user_id?: string;
  similarity_score: number;
  message: string;
}

export async function validateSelfie(
  imageBlob: Blob,
  options?: { checkIdentity?: boolean; userId?: string }
): Promise<SelfieValidationResponse> {
  const formData = new FormData();
  formData.append("file", imageBlob, "selfie.jpg");
  formData.append("check_identity", String(options?.checkIdentity ?? false));
  if (options?.userId) {
    formData.append("user_id", options.userId);
  }

  const res = await fetch(`${API_BASE}/selfie/validate`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(error.detail || `Validation failed (${res.status})`);
  }

  return res.json();
}

export async function registerSelfie(
  imageBlob: Blob,
  userId: string,
  metadata?: Record<string, unknown>
): Promise<RegisterSelfieResponse> {
  const formData = new FormData();
  formData.append("file", imageBlob, "selfie.jpg");
  formData.append("user_id", userId);
  if (metadata) {
    formData.append("metadata", JSON.stringify(metadata));
  }

  const res = await fetch(`${API_BASE}/selfie/register`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(error.detail || `Registration failed (${res.status})`);
  }

  return res.json();
}

export async function matchSelfie(
  imageBlob: Blob,
  userId?: string
): Promise<MatchSelfieResponse> {
  const formData = new FormData();
  formData.append("file", imageBlob, "selfie.jpg");
  if (userId) formData.append("user_id", userId);

  const res = await fetch(`${API_BASE}/selfie/match`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(error.detail || `Match failed (${res.status})`);
  }

  return res.json();
}
