
import time
import numpy as np
import cv2
import logging
import os
os.environ["TF_USE_LEGACY_KERAS"] = "1"
logging.basicConfig(level=logging.INFO)

from services.liveness_service import check_liveness

def benchmark_liveness():
    # Huge image
    width, height = 3000, 4000
    print(f"Creating dummy image ({width}x{height})...")
    img_large = np.zeros((height, width, 3), dtype=np.uint8)
    cv2.rectangle(img_large, (1000, 1000), (2000, 2500), (200, 200, 200), -1)
    
    # Resized image
    img_small = cv2.resize(img_large, (800, 600))
    print(f"Created small image (800x600)")

    print("\n--- Benchmark: Liveness Check ---")
    
    # Test Small First (if this is slow, Big will be impossible)
    print("Testing Small Image (800x600)...")
    start = time.time()
    try:
        check_liveness(img_small)
        print(f"Small Image Liveness: {time.time() - start:.4f}s")
    except Exception as e:
        print(f"Small Image Failed: {e}")

    # Test Big
    print("\nTesting Big Image (3000x4000)...")
    start = time.time()
    try:
        # We'll set a simplified timeout notion by printing start
        check_liveness(img_large)
        print(f"Big Image Liveness: {time.time() - start:.4f}s")
    except Exception as e:
        print(f"Big Image Failed: {e}")

if __name__ == "__main__":
    benchmark_liveness()
