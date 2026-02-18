
import logging
import numpy as np
import cv2
import time
from services.face_service import detect_faces, get_face_embedding
from services.liveness_service import check_liveness

logger = logging.getLogger(__name__)

def warmup_models():
    """
    Run a dummy inference on startup to load heavy DeepFace models into memory.
    This prevents the first user request from timing out while models download/load.
    """
    logger.info("Initializing AI models (Warm-up)...")
    start_time = time.time()

    # Create a small dummy image (black square with white rectangle)
    # 512x512 is a reasonable size to trigger all resizing logic
    img = np.zeros((512, 512, 3), dtype=np.uint8)
    cv2.rectangle(img, (150, 150), (350, 350), (200, 200, 200), -1)
    
    try:
        # 1. Warm up Face Detection
        logger.info("Warming up Face Detection...")
        _, aligned_face = detect_faces(img)
        
        # 2. Warm up Embedding Model (Facenet512)
        logger.info("Warming up Embedding Model (Facenet512)...")
        get_face_embedding(img, face_image=aligned_face)
        
        # 3. Warm up Liveness (Anti-spoofing)
        # Note: Liveness check might fail on dummy image, but models will load.
        logger.info("Warming up Liveness Check...")
        check_liveness(img)
        
        elapsed = time.time() - start_time
        logger.info(f"Warm-up complete! Models loaded in {elapsed:.2f}s")
        
    except Exception as e:
        logger.warning(f"Warm-up encountered an error (non-fatal): {e}")
        # We don't want to crash the server if warm-up fails, 
        # but it means the first request might still be slow.
