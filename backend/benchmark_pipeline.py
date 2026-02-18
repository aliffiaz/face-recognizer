
import time
import numpy as np
import cv2
import logging
import os

# Set env var for legacy keras
os.environ["TF_USE_LEGACY_KERAS"] = "1"
logging.basicConfig(level=logging.INFO)

from services.face_service import detect_faces, get_face_embedding
from services.liveness_service import check_liveness
from services.quality_service import check_quality
from config import get_settings

def benchmark_pipeline():
    print(f"Current Detector Backend: {get_settings().DETECTOR_BACKEND}")
    
    # Create a LARGE dummy image (e.g., 4K resolution) to simulate a raw phone selfie
    # High resolution requires more processing power
    width, height = 3000, 4000
    print(f"Creating dummy image ({width}x{height})...")
    img = np.zeros((height, width, 3), dtype=np.uint8)
    # Draw a face
    cv2.rectangle(img, (1000, 1000), (2000, 2500), (200, 200, 200), -1)
    cv2.circle(img, (1300, 1500), 100, (0, 0, 0), -1)
    cv2.circle(img, (1700, 1500), 100, (0, 0, 0), -1)
    
    print("\n--- Starting Breakdown ---")
    
    # 1. Resize (Simulate what we SHOULD be doing)
    start_resize = time.time()
    # Let's see how long current pipeline takes WITHOUT resize first? 
    # Actually, let's test the current raw logic.
    print("Step 0: Processing Raw Image (No Resize)")
    
    # 2. Detect
    start = time.time()
    face_result, aligned_face = detect_faces(img)
    print(f"1. Face Detection ({get_settings().DETECTOR_BACKEND}): {time.time() - start:.4f}s")
    
    # 3. Liveness
    start = time.time()
    # Liveness check internally uses DeepFace again
    liveness = check_liveness(img)
    print(f"2. Liveness Check: {time.time() - start:.4f}s")
    
    # 4. Quality
    start = time.time()
    quality = check_quality(img, face_result.bounding_box)
    print(f"3. Quality Check: {time.time() - start:.4f}s")
    
    # 5. Embedding
    start = time.time()
    if aligned_face is not None:
        emb = get_face_embedding(img, face_image=aligned_face)
        print(f"4. Embedding (Optimized): {time.time() - start:.4f}s")
    else:
        print("4. Embedding: Skipped (No face)")

    print("\n--- End of Benchmark ---")

if __name__ == "__main__":
    benchmark_pipeline()
