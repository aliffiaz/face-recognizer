import numpy as np
import cv2
from deepface import DeepFace
import logging
from typing import Tuple

from config import get_settings
from schemas import LivenessResult, ValidationStatus

logger = logging.getLogger(__name__)
settings = get_settings()


def check_liveness(image: np.ndarray) -> LivenessResult:
    """
    Passive liveness detection using texture analysis and Anti-spoofing models.

    Strategy: multi-cue passive liveness —
      1. Texture analysis (LBP - Local Binary Patterns) to detect printed photos
      2. Frequency domain analysis to detect screens/moiré patterns
      3. DeepFace anti-spoofing model (when available)
    """
    try:
        # --- Cue 1: DeepFace anti-spoofing ---
        try:
            result = DeepFace.extract_faces(
                img_path=image,
                detector_backend="opencv",
                enforce_detection=False,
                anti_spoofing=True
            )
            if result and len(result) > 0:
                is_real = result[0].get("is_real", None)
                antispoof_score = result[0].get("antispoof_score", 0.5)

                if is_real is not None:
                    if not is_real:
                        return LivenessResult(
                            is_live=False,
                            confidence=round(1.0 - antispoof_score, 4),
                            spoofing_detected=True,
                            status=ValidationStatus.FAIL,
                            message="Spoofing detected. Please use a live camera feed."
                        )
        except Exception:
            # Anti-spoofing not available in all DeepFace versions — fall through
            pass

        # --- Cue 2: LBP texture analysis ---
        lbp_score = _lbp_liveness_score(image)

        # --- Cue 3: Frequency analysis for screen moire ---
        freq_score = _frequency_liveness_score(image)

        # Combine scores — weighted average
        combined_score = (lbp_score * 0.5) + (freq_score * 0.5)

        if combined_score < settings.LIVENESS_THRESHOLD:
            return LivenessResult(
                is_live=False,
                confidence=round(combined_score, 4),
                spoofing_detected=True,
                status=ValidationStatus.FAIL,
                message="Image appears to be from a printed photo or screen. Please take a live selfie."
            )

        return LivenessResult(
            is_live=True,
            confidence=round(combined_score, 4),
            spoofing_detected=False,
            status=ValidationStatus.PASS,
            message="Liveness check passed."
        )

    except Exception as e:
        logger.error(f"Liveness check error: {e}")
        # Fail open with warning — don't block on liveness error
        return LivenessResult(
            is_live=True,
            confidence=0.5,
            spoofing_detected=False,
            status=ValidationStatus.WARNING,
            message=f"Liveness check inconclusive: {str(e)}"
        )


def _lbp_liveness_score(image: np.ndarray) -> float:
    """
    Local Binary Pattern texture analysis.
    Real faces have richer micro-texture variation than printed/screen images.
    Returns a score 0.0–1.0 where higher = more likely live.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image

    # Compute LBP manually (uniform LBP)
    radius = 3
    n_points = 8 * radius
    lbp = _compute_lbp(gray, radius, n_points)

    # Histogram of LBP codes
    hist, _ = np.histogram(lbp.ravel(), bins=256, range=(0, 256))
    hist = hist.astype(float)
    hist /= (hist.sum() + 1e-6)

    # Entropy of histogram — real faces have higher entropy
    entropy = -np.sum(hist * np.log2(hist + 1e-9))
    max_entropy = np.log2(256)

    # Normalize to 0-1
    score = min(entropy / max_entropy, 1.0)

    # Threshold tuning: real face LBP entropy typically > 0.6 of max
    return float(score)


def _compute_lbp(gray: np.ndarray, radius: int, n_points: int) -> np.ndarray:
    """Simple LBP implementation without scikit-image dependency."""
    rows, cols = gray.shape
    lbp = np.zeros_like(gray, dtype=np.uint8)

    for i in range(radius, rows - radius):
        for j in range(radius, cols - radius):
            center = gray[i, j]
            code = 0
            for k in range(n_points):
                angle = 2 * np.pi * k / n_points
                x = int(i + radius * np.cos(angle))
                y = int(j - radius * np.sin(angle))
                x = max(0, min(rows - 1, x))
                y = max(0, min(cols - 1, y))
                if gray[x, y] >= center:
                    code |= (1 << k)
            lbp[i, j] = code % 256

    return lbp


def _frequency_liveness_score(image: np.ndarray) -> float:
    """
    Frequency domain analysis to detect moiré patterns from screens.
    Screens introduce regular high-frequency patterns.
    Returns score 0.0–1.0 where higher = more likely live.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
    gray = cv2.resize(gray, (256, 256))

    # FFT
    f = np.fft.fft2(gray.astype(float))
    fshift = np.fft.fftshift(f)
    magnitude = np.abs(fshift)

    # High-frequency energy ratio
    rows, cols = magnitude.shape
    center_r, center_c = rows // 2, cols // 2
    radius = min(rows, cols) // 4

    # Create circular mask for center (low freq)
    y, x = np.ogrid[:rows, :cols]
    low_freq_mask = (x - center_c) ** 2 + (y - center_r) ** 2 <= radius ** 2

    low_freq_energy = magnitude[low_freq_mask].sum()
    total_energy = magnitude.sum() + 1e-6
    high_freq_ratio = 1.0 - (low_freq_energy / total_energy)

    # Real faces have moderate high-frequency content
    # Very high → moiré pattern (screen), very low → extremely blurry
    # Ideal range: 0.3–0.7
    if 0.25 <= high_freq_ratio <= 0.75:
        return 0.9
    elif high_freq_ratio > 0.75:
        # Unusually high freq → likely screen/pattern
        return max(0.1, 1.0 - high_freq_ratio)
    else:
        return 0.7  # Low freq is acceptable (slightly blurry but real)
